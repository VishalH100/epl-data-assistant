import time
import pandas as pd
from ask_data import question_to_sql, check_sql, add_limit, con

# Each test: (question, "gold" SQL that we know gives the right answer)
TESTS = [
    ("How many matches are in the database?",
     "SELECT COUNT(*) AS n FROM matches"),
    ("How many matches ended in a draw?",
     "SELECT COUNT(*) AS n FROM matches WHERE Result='D'"),
    ("What is the average number of goals per match in each season?",
     "SELECT Season, ROUND(AVG(Home_Goals+Away_Goals),2) AS avg_goals FROM matches GROUP BY Season"),
    ("What was the highest scoring match?",
     "SELECT Season, Home_Team, Away_Team, Home_Goals, Away_Goals FROM matches "
     "WHERE Home_Goals+Away_Goals=(SELECT MAX(Home_Goals+Away_Goals) FROM matches)"),
    ("Which match had the biggest winning margin?",
     "SELECT Season, Home_Team, Away_Team, Home_Goals, Away_Goals FROM matches "
     "WHERE ABS(Home_Goals-Away_Goals)=(SELECT MAX(ABS(Home_Goals-Away_Goals)) FROM matches)"),
    ("How many home wins did Liverpool have in 2019-2020?",
     "SELECT COUNT(*) AS n FROM matches WHERE Home_Team='Liverpool' AND Season='2019-2020' AND Result='H'"),
    ("What was the average attendance in 2018-2019?",
     "SELECT ROUND(AVG(Attendance),0) AS avg_att FROM matches WHERE Season='2018-2019' AND Attendance IS NOT NULL"),
    ("How many matches did Manchester United win in total in 2021-2022?",
     "SELECT COUNT(*) AS n FROM matches WHERE Season='2021-2022' AND "
     "((Home_Team='Manchester Utd' AND Result='H') OR (Away_Team='Manchester Utd' AND Result='A'))"),
    ("Which team scored the most goals in total in 2022-2023?",
     "SELECT team, goals FROM (SELECT team, SUM(g) AS goals FROM ("
     "SELECT Home_Team AS team, Home_Goals AS g FROM matches WHERE Season='2022-2023' "
     "UNION ALL SELECT Away_Team, Away_Goals FROM matches WHERE Season='2022-2023') GROUP BY team) "
     "WHERE goals=(SELECT MAX(goals) FROM (SELECT team, SUM(g) AS goals FROM ("
     "SELECT Home_Team AS team, Home_Goals AS g FROM matches WHERE Season='2022-2023' "
     "UNION ALL SELECT Away_Team, Away_Goals FROM matches WHERE Season='2022-2023') GROUP BY team))"),
    ("Which referee officiated the most matches?",
     "SELECT Referee, COUNT(*) AS n FROM matches GROUP BY Referee "
     "HAVING n=(SELECT MAX(c) FROM (SELECT COUNT(*) AS c FROM matches GROUP BY Referee))"),
]


def same_value(gold, ai):
    """Numbers match within a small tolerance; text must match exactly."""
    try:
        g, a = float(gold), float(ai)
        return abs(g - a) <= max(0.05, 0.0005 * abs(g))
    except (TypeError, ValueError):
        return str(gold).strip() == str(ai).strip()


def is_correct(gold, ai):
    """Right number of rows, and every gold value appears in the AI result."""
    if len(gold) != len(ai):
        return False
    ai_cells = list(ai.to_numpy().ravel())
    for g in gold.to_numpy().ravel():
        if not any(same_value(g, a) for a in ai_cells):
            return False
    return True


def run_ai(question):
    """Run the assistant the same way ask() does, with one retry."""
    last_sql, last_error, sql = None, None, None
    for attempt in range(2):
        sql = question_to_sql(question, last_sql, last_error)
        if not sql:
            return "NO_ANSWER", None, None
        ok, info = check_sql(sql)
        if not ok:
            return "BLOCKED", sql, None
        last_sql = add_limit(info)
        try:
            return "RAN", sql, pd.read_sql(last_sql, con)
        except Exception as e:
            last_error = str(e)
    return "ERROR", sql, None


rows = []
for i, (question, gold_sql) in enumerate(TESTS, start=1):
    gold = pd.read_sql(gold_sql, con)
    status, sql, result = run_ai(question)
    if status == "RAN":
        status = "PASS" if is_correct(gold, result) else "WRONG"
    print(f"{i:>2}. {status:<9} {question}")
    rows.append({"question": question, "status": status, "ai_sql": sql})
    time.sleep(5)  # stay under the free-tier rate limit

passed = sum(r["status"] == "PASS" for r in rows)
print(f"\nScore: {passed}/{len(TESTS)}")

pd.DataFrame(rows).to_csv("data/eval_results.csv", index=False)
print("Details saved to data/eval_results.csv")
for r in rows:
    if r["status"] != "PASS":
        print(f"\nFAILED ({r['status']}): {r['question']}\n{r['ai_sql']}")