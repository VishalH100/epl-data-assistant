import re
import time
import pandas as pd
from agent import ask_agent

# (question, patterns the final answer must contain)
TESTS = [
    ("How many matches are in the database?", [r"1,?900"]),
    ("How many matches ended in a draw?", [r"\b421\b"]),
    ("How many home wins did Liverpool have in 2019-2020?", [r"\b18\b"]),
    ("Which team scored the most goals in total in 2022-2023?", [r"manchester city", r"\b94\b"]),
    ("Which referee officiated the most matches?", [r"anthony taylor"]),
    ("How many goals were scored in total across all seasons?", [r"5,?285"]),
    ("How many points did Manchester City finish with in 2018-2019?", [r"\b98\b"]),
    ("What was Liverpool's goal difference in 2019-2020?", [r"52"]),
    ("What was Arsenal's biggest win in 2022-2023?", [r"5-0"]),
    ("Which team won the title in 2020-2021?", [r"manchester city"]),
    ("What was Leicester City's heaviest defeat in 2019-2020?", [r"0-4", r"liverpool"]),
    ("What position did Chelsea finish in 2021-2022?", [r"\b(3|3rd|third)\b"]),
]

print("Starting evaluation...", flush=True)
rows = []
for i, (question, patterns) in enumerate(TESTS, start=1):
    out = ask_agent(question)
    ok = all(re.search(p, out["answer"], re.IGNORECASE) for p in patterns)
    tools = ", ".join(s["tool"] for s in out["steps"]) or "none"
    print(f"{i:>2}. {'PASS' if ok else 'FAIL'}  tools: {tools:<40} {question}")
    rows.append({"question": question, "status": "PASS" if ok else "FAIL", "tools": tools, "answer": out["answer"]})
    time.sleep(8)  # stay under the free-tier rate limit

passed = sum(r["status"] == "PASS" for r in rows)
print(f"\nAgent score: {passed}/{len(TESTS)}")
pd.DataFrame(rows).to_csv("data/agent_eval_results.csv", index=False)
print("Details saved to data/agent_eval_results.csv")
for r in rows:
    if r["status"] == "FAIL":
        print(f"\nFAILED: {r['question']}\n  tools: {r['tools']}\n  answer: {r['answer']}")

try:  # make sure traces are sent before the script ends
    from langfuse import get_client
    get_client().flush()
except Exception:
    pass