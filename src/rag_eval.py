import re
import sys
import time
import pandas as pd
import rag

# (question, team and season of the report that holds the answer, patterns the answer must contain)
TESTS = [
    ("How many points did Manchester City finish with in 2018-2019?", ("Manchester City", "2018-2019"), [r"\b98\b"]),
    ("What was Liverpool's goal difference in 2019-2020?", ("Liverpool", "2019-2020"), [r"52"]),
    ("What was Arsenal's biggest win in 2022-2023?", ("Arsenal", "2022-2023"), [r"5-0"]),
    ("How many clean sheets did Manchester City keep in 2018-2019?", ("Manchester City", "2018-2019"), [r"\b20\b"]),
    ("Which team won the title in 2020-2021?", ("all", "2020-2021"), [r"manchester city"]),
    ("How many goals were scored in the 2021-2022 season?", ("all", "2021-2022"), [r"1,?071"]),
    ("What was Leicester City's heaviest defeat in 2019-2020?", ("Leicester City", "2019-2020"), [r"0-4", r"liverpool"]),
    ("Did Newcastle United score more or fewer goals than their xG suggested in 2022-2023?", ("Newcastle Utd", "2022-2023"), [r"\bfewer\b"]),
    ("How many away wins did Tottenham have in 2018-2019?", ("Tottenham", "2018-2019"), [r"\b11\b"]),
    ("What position did Chelsea finish in 2021-2022?", ("Chelsea", "2021-2022"), [r"\b(3|3rd|third)\b"]),
]

mode = "nofilter" if len(sys.argv) > 1 and sys.argv[1] == "nofilter" else "filter"
rag.USE_FILTERS = (mode == "filter")
print(f"Running RAG evaluation with metadata filters {'ON' if rag.USE_FILTERS else 'OFF'}\n")

rows = []
for i, (question, (team, season), patterns) in enumerate(TESTS, start=1):
    reply, hits = rag.rag_answer(question)
    found = any(m["team"] == team and m["season"] == season for _, m, _ in hits)
    ok = bool(reply) and all(re.search(p, reply, re.IGNORECASE) for p in patterns)
    status = "PASS" if (found and ok) else ("RETRIEVAL MISS" if not found else "ANSWER WRONG")
    print(f"{i:>2}. {status:<15} {question}")
    rows.append({"question": question, "status": status, "retrieved": "; ".join(f"{m['team']} {m['season']}" for _, m, _ in hits), "answer": reply})
    time.sleep(5)  # stay under the free-tier rate limit

n = len(TESTS)
hit = sum(r["status"] != "RETRIEVAL MISS" for r in rows)
passed = sum(r["status"] == "PASS" for r in rows)
print(f"\nRetrieval found the right report: {hit}/{n}")
print(f"Fully correct answers:            {passed}/{n}")
pd.DataFrame(rows).to_csv(f"data/rag_eval_{mode}.csv", index=False)
print(f"Details saved to data/rag_eval_{mode}.csv")
for r in rows:
    if r["status"] != "PASS":
        print(f"\n{r['status']}: {r['question']}\n  retrieved: {r['retrieved']}\n  answer: {r['answer']}")