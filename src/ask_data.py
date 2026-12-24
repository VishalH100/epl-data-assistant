import os
import re
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.1-flash-lite"

# Protection 1: open the database in READ-ONLY mode
# con = sqlite3.connect("file:data/epl.db?mode=ro", uri=True)
con = sqlite3.connect("file:data/epl.db?mode=ro", uri=True, check_same_thread=False)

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
- To calculate a team's total goal difference in ONE row (do NOT use UNION ALL without summing), use:
  SELECT SUM(CASE WHEN Home_Team = 'Team' THEN Home_Goals - Away_Goals WHEN Away_Team = 'Team' THEN Away_Goals - Home_Goals ELSE 0 END) AS Goal_Difference FROM matches WHERE Season = 'YYYY-YYYY';
- When answering "which team" or "which referee" (superlative/ranking questions), ALWAYS include BOTH the name AND the calculated metric (e.g., total goals, match count) in the SELECT columns, ordered descending (e.g., ORDER BY metric DESC LIMIT 1).

  
Rules:
- Total goals in a match = Home_Goals + Away_Goals
- To count a team's results, look at both Home_Team and Away_Team
- Ignore NULL attendance when averaging
- For "highest", "most" or "lowest" questions, never use LIMIT 1. Return every row tied for the top value (for example, compare with a subquery that finds the maximum).
- "Season" is the football season (for example '2021-2022'). If the user mentions only a calendar year like 2022, filter by the year in Date (matches played in that calendar year) and say so, never by Season alone.
"""

# Protection 2: words that should never appear in a read-only query
BLOCKED = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|truncate)\b",
    re.IGNORECASE,
)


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


def check_sql(sql):
    """Return (True, cleaned_sql) if the query is safe, else (False, reason)."""
    s = sql.strip().rstrip(";").strip()
    if not s.lower().startswith(("select", "with")):
        return False, "it is not a SELECT query"
    if ";" in s:
        return False, "it contains more than one statement"
    if BLOCKED.search(s):
        return False, "it contains a word that could change data"
    return True, s


def add_limit(sql, n=200):
    """Protection 3: never return more than n rows."""
    if re.search(r"\blimit\b", sql, re.IGNORECASE):
        return sql
    return f"SELECT * FROM ({sql}) LIMIT {n}"


def call_llm(prompt):
    """Call the AI, and handle problems such as quota or network errors."""
    try:
        reply = client.models.generate_content(model=MODEL, contents=prompt)
        return reply.text.strip()
    except Exception as e:
        print("The AI service had a problem:", e)
        print("If it mentions 429 or quota, wait a minute and try again.")
        return None


def question_to_sql(question, last_sql=None, last_error=None):
    """Ask the AI to turn a question into SQL (with an optional retry hint)."""
    retry = ""
    if last_error:
        retry = f"\nYour previous query was:\n{last_sql}\nIt failed with this error: {last_error}\nWrite a corrected query.\n"
    prompt = f"""You write SQLite queries.
{get_schema()}
{COLUMN_NOTES}
{retry}
Write ONE SQLite SELECT query that answers the question below.
Your whole reply must be the SQL query and nothing else: no explanation, no comments, no backticks.

Question: {question}"""
    text = call_llm(prompt)
    return clean_sql(text) if text else None


def explain(question, result):
    """Ask the AI to explain the result in plain English."""
    prompt = f"""Question: {question}
Query result:
{result.head(20).to_string(index=False)}

Answer the question in one or two plain sentences using only this result."""
    return call_llm(prompt)


def ask(question):
    result = None
    last_sql, last_error = None, None

    # Protection 4: if the SQL fails, give the AI the error and let it try once more
    for attempt in range(2):
        text = question_to_sql(question, last_sql, last_error)
        if text is None:
            return
        print("\nSQL written by the AI:\n" + text + "\n")

        ok, info = check_sql(text)
        if not ok:
            print("Stopped: " + info + ".")
            return

        last_sql = add_limit(info)
        try:
            result = pd.read_sql(last_sql, con)
            break
        except Exception as e:
            last_error = str(e)
            print("That query failed:", last_error)
            if attempt == 0:
                print("Asking the AI to fix it...")

    if result is None:
        print("Sorry, I could not get an answer for that question.")
        return
    if result.empty:
        print("The query ran but found no rows.")
        return

    print(result.head(20).to_string(index=False))
    answer = explain(question, result)
    if answer:
        print("\nAnswer:", answer)


if __name__ == "__main__":
    ask(input("Ask a question about the matches: "))