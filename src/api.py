import json
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from ask_data import question_to_sql, check_sql, add_limit, explain, con
import rag

app = FastAPI(title="EPL Data Assistant API")


class Question(BaseModel):
    question: str
    mode: str = "sql"  # "sql" = match database, "rag" = season reports


@app.get("/health")
def health():
    return {"status": "ok"}


def run_sql_flow(question):
    last_sql, last_error, result = None, None, None
    for attempt in range(2):  # one retry, giving the AI the error message
        sql = question_to_sql(question, last_sql, last_error)
        if sql is None:
            raise HTTPException(status_code=503, detail="The AI service had a problem. Try again in a minute.")
        ok, info = check_sql(sql)
        if not ok:
            return {"mode": "sql", "sql": sql, "answer": None, "rows": [], "error": f"Blocked for safety: {info}."}
        last_sql = add_limit(info)
        try:
            result = pd.read_sql(last_sql, con)
            break
        except Exception as e:
            last_error = str(e)
    if result is None:
        return {"mode": "sql", "sql": last_sql, "answer": None, "rows": [], "error": f"The query failed: {last_error}"}
    if result.empty:
        return {"mode": "sql", "sql": last_sql, "answer": "The query ran but found no rows.", "rows": [], "error": None}
    answer = explain(question, result) or "(No explanation available, see the table.)"
    rows = json.loads(result.head(50).to_json(orient="records"))  # turns missing values into null
    return {"mode": "sql", "sql": last_sql, "answer": answer, "rows": rows, "error": None}


def run_rag_flow(question):
    reply, hits = rag.rag_answer(question)
    if reply is None:
        raise HTTPException(status_code=503, detail="The AI service had a problem. Try again in a minute.")
    sources = [{"team": m["team"], "season": m["season"], "chunk": m["chunk"],
                "distance": round(d, 3), "text": doc} for doc, m, d in hits]
    return {"mode": "rag", "answer": reply, "sources": sources, "error": None}


@app.post("/ask")
def ask(body: Question):
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Please type a question.")
    if len(question) > 500:
        raise HTTPException(status_code=400, detail="Question is too long (500 characters maximum).")
    if body.mode == "sql":
        return run_sql_flow(question)
    if body.mode == "rag":
        return run_rag_flow(question)
    raise HTTPException(status_code=400, detail="mode must be 'sql' or 'rag'.")