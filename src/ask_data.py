import os
import re
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.1-flash-lite"

con = sqlite3.connect("data/epl.db")

COLUMN_NOTES = """
Table matches has one row per Premier League match, seasons 2018-2019 to 2022-2023.
Columns:
- Season (text like '2022-2023'), Week (1-38), Date (YYYY-MM-DD), Time
- Home_Team, Away_Team: exact names such as 'Manchester Utd', 'Manchester City',
  'Newcastle Utd', "Nott'ham Forest", 'Tottenham', 'Wolves', 'West Ham', 'West Brom'
- Home_Goals, Away_Goals: full-time goals
- Result: 'H' = home win, 'D' = draw, 'A' = away win
- Home_xG, Away_xG: expected goals
- Attendance (can be NULL, mainly 2019-2021), Venue, Referee
- B365H, B365D, B365A: Bet365 odds for home win, draw, away win
Rules:
- Total goals in a match = Home_Goals + Away_Goals
- To count a team's results, look at both Home_Team and Away_Team
- Ignore NULL attendance when averaging
- For "highest", "most" or "lowest" questions, never use LIMIT 1. Return every row tied for the top value (for example, compare with a subquery that finds the maximum).
"""


def get_schema():
    """Show the AI what the table looks like."""
    cols = pd.read_sql("PRAGMA table_info(matches)", con)["name"].tolist()
    sample = pd.read_sql("SELECT * FROM matches LIMIT 3", con).to_string()
    return "Table: matches\nColumns: " + ", ".join(cols) + "\nSample rows:\n" + sample


def clean_sql(text):
    """Keep only the SQL, even if the AI adds explanation around it."""
    text = text.replace("```sql", "").replace("```", "")
    match = re.search(r"^\s*(SELECT|WITH)\b", text, flags=re.IGNORECASE | re.MULTILINE)
    if not match:
        return text.strip()
    text = text[match.start():]
    if ";" in text:
        text = text[: text.index(";") + 1]
    return text.strip()


def question_to_sql(question):
    """Ask the AI to turn a question into SQL."""
    prompt = f"""You write SQLite queries.
{get_schema()}
{COLUMN_NOTES}

Write ONE SQLite SELECT query that answers the question below.
Your whole reply must be the SQL query and nothing else: no explanation, no comments, no backticks.

Question: {question}"""
    reply = client.models.generate_content(model=MODEL, contents=prompt)
    return clean_sql(reply.text)


def explain(question, result):
    """Ask the AI to explain the result in plain English."""
    prompt = f"""Question: {question}
Query result:
{result.head(20).to_string(index=False)}

Answer the question in one or two plain sentences using only this result."""
    reply = client.models.generate_content(model=MODEL, contents=prompt)
    return reply.text.strip()


def ask(question):
    sql = question_to_sql(question)
    print("\nSQL written by the AI:\n" + sql + "\n")

    # Safety check: only allow a single read-only query
    if not sql.lower().startswith(("select", "with")) or sql.rstrip(";").count(";") > 0:
        print("Stopped: the AI did not write a single SELECT query.")
        return

    try:
        result = pd.read_sql(sql, con)
    except Exception as e:
        print("The SQL failed to run:", e)
        return

    print(result.head(20).to_string(index=False))
    print("\nAnswer:", explain(question, result))


if __name__ == "__main__":
    ask(input("Ask a question about the matches: "))