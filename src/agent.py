import os
from typing import Annotated, TypedDict

import pandas as pd
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from ask_data import COLUMN_NOTES, add_limit, check_sql, con, get_schema
import rag

MODEL = "gemini-3.1-flash-lite"  # use the model name that works for you


# ---------- Tool 1: exact answers from the match database ----------
@tool
def run_sql_query(sql: str) -> str:
    """Run ONE read-only SQLite SELECT query on the 'matches' table and return the rows.
    Use this for counts, totals, averages, rankings, records and any exact number."""
    ok, info = check_sql(sql)
    if not ok:
        return f"Query refused: {info}. Write a single SELECT query."
    try:
        result = pd.read_sql(add_limit(info), con)
    except Exception as e:
        return f"The query failed with this error: {e}. Fix the SQL and try again."
    if result.empty:
        return "The query ran but returned no rows."
    return result.head(30).to_string(index=False)


# ---------- Tool 2: descriptions from the season reports ----------
@tool
def search_season_reports(query: str) -> str:
    """Search written season reports for each team (position, points, record, biggest win,
    heaviest defeat, clean sheets, xG) and season overviews. Include the team name and the
    season in the query, for example 'Liverpool 2019-2020'. Use this to describe a team's season."""
    try:
        hits = rag.retrieve(query, n=4)
    except Exception as e:
        return f"Search failed: {e}"
    return "\n\n".join(
        f"[{i}] ({m['team']} | {m['season']}) {doc}" for i, (doc, m, dist) in enumerate(hits, start=1)
    )


TOOLS = [run_sql_query, search_season_reports]

SYSTEM_PROMPT = f"""You answer questions about Premier League matches from 2018-2019 to 2022-2023.
You have two tools:
- run_sql_query: for exact numbers, counts, totals, averages, rankings and records.
- search_season_reports: for descriptions of one team's season, or a season overview.
Rules:
- Use only information returned by the tools. Never invent numbers.
- If a query fails, fix it and try once more. If you still cannot answer, say so.
- Keep the final answer short (one to three sentences). Say which tool the facts came from.
- For search results, cite the source numbers like [1].

Database details:
{get_schema()}
{COLUMN_NOTES}"""


# ---------- The agent graph ----------
class State(TypedDict):
    messages: Annotated[list, add_messages]


llm = ChatGoogleGenerativeAI(model=MODEL, google_api_key=os.getenv("GEMINI_API_KEY"), temperature=0)
llm_with_tools = llm.bind_tools(TOOLS)


def call_model(state: State):
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    return {"messages": [llm_with_tools.invoke(messages)]}


builder = StateGraph(State)
builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(TOOLS))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)  # tool call -> "tools", otherwise -> END
builder.add_edge("tools", "agent")
graph = builder.compile()


# ---------- Optional tracing with Langfuse ----------
def get_handler():
    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        try:
            from langfuse.langchain import CallbackHandler
            return CallbackHandler()
        except Exception as e:
            print("Langfuse tracing is off:", e)
    return None


def text_of(content):
    """Message content can be a string or a list of parts, depending on the library version."""
    if isinstance(content, str):
        return content
    parts = []
    for p in content or []:
        parts.append(p.get("text", "") if isinstance(p, dict) else str(p))
    return "".join(parts)


def ask_agent(question):
    """Run the agent. Returns {'answer': str, 'steps': [{'tool', 'input', 'output'}]}."""
    config = {"recursion_limit": 25}
    handler = get_handler()
    if handler:
        config["callbacks"] = [handler]
    try:
        final = graph.invoke({"messages": [HumanMessage(content=question)]}, config=config)
    except Exception as e:
        return {"answer": f"Sorry, the agent hit a problem: {e}", "steps": []}

    steps, calls = [], {}
    for msg in final["messages"]:
        if isinstance(msg, AIMessage):
            for c in msg.tool_calls or []:
                calls[c["id"]] = {"tool": c["name"], "input": c["args"], "output": None}
                steps.append(calls[c["id"]])
        elif isinstance(msg, ToolMessage) and msg.tool_call_id in calls:
            calls[msg.tool_call_id]["output"] = text_of(msg.content)

    answer = text_of(final["messages"][-1].content).strip() or "(The agent returned no answer.)"
    return {"answer": answer, "steps": steps}


if __name__ == "__main__":
    out = ask_agent(input("Ask the agent: "))
    for s in out["steps"]:
        print(f"\nTOOL: {s['tool']}\nINPUT: {s['input']}\nOUTPUT:\n{s['output']}")
    print("\nANSWER:", out["answer"])
