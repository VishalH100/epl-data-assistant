import json
import re
import chromadb
from ask_data import call_llm  # reuse the AI helper from your SQL assistant

USE_FILTERS = True  # set to False to see how plain similarity search behaves

client = chromadb.PersistentClient(path="data/chroma")
collection = client.get_collection("epl_reports")

with open("data/reports.json", encoding="utf-8") as f:
    _reports = json.load(f)
TEAMS = sorted({r["metadata"]["team"] for r in _reports if r["metadata"]["team"] != "all"})
SEASONS = {r["metadata"]["season"] for r in _reports}

# Other ways people write team names -> the exact name used in the data
ALIASES = {
    "manchester united": "Manchester Utd", "man united": "Manchester Utd", "man utd": "Manchester Utd",
    "man city": "Manchester City", "newcastle united": "Newcastle Utd", "newcastle": "Newcastle Utd",
    "spurs": "Tottenham", "tottenham hotspur": "Tottenham", "nottingham forest": "Nott'ham Forest",
    "leicester": "Leicester City", "leeds": "Leeds United", "norwich": "Norwich City",
    "cardiff": "Cardiff City", "sheffield united": "Sheffield Utd", "west bromwich albion": "West Brom",
    "huddersfield town": "Huddersfield", "brighton and hove albion": "Brighton",
}


def find_teams(question):
    q = question.lower()
    found = set()
    for name in TEAMS:
        if re.search(r"\b" + re.escape(name.lower()) + r"\b", q):
            found.add(name)
    for alias, name in ALIASES.items():
        if re.search(r"\b" + re.escape(alias) + r"\b", q):
            found.add(name)
    return sorted(found)


def find_season(question):
    m = re.search(r"\b(20\d\d)\s*[-/]\s*(?:20)?(\d\d)\b", question)
    if m:
        season = f"{m.group(1)}-20{m.group(2)}"
        if season in SEASONS:
            return season
    return None


def build_filter(question):
    """Turn team and season names in the question into a Chroma 'where' filter."""
    teams, season = find_teams(question), find_season(question)
    conditions = []
    if len(teams) == 1:
        conditions.append({"team": teams[0]})
    elif len(teams) > 1:
        conditions.append({"team": {"$in": teams}})
    if season:
        conditions.append({"season": season})
    if not conditions:
        return None
    return conditions[0] if len(conditions) == 1 else {"$and": conditions}


def retrieve(question, n=4):
    """Find the n chunks whose meaning is closest to the question."""
    args = {"query_texts": [question], "n_results": n}
    where = build_filter(question) if USE_FILTERS else None
    if where:
        args["where"] = where
    res = collection.query(**args)
    return list(zip(res["documents"][0], res["metadatas"][0], res["distances"][0]))


def rag_answer(question, n=4):
    """Return (answer_text, hits). Used by the API and by the evaluation script."""
    hits = retrieve(question, n)
    context = "\n\n".join(f"[{i}] {doc}" for i, (doc, meta, dist) in enumerate(hits, start=1))
    prompt = f"""Answer the question using ONLY the numbered sources below.
After each fact, add the source number in square brackets, like [1].
If the sources do not contain the answer, reply exactly: I could not find that in the reports.

Sources:
{context}

Question: {question}"""
    return call_llm(prompt), hits


def answer(question, n=4):
    reply, hits = rag_answer(question, n)
    if reply is None:
        return
    print("\nAnswer:", reply)
    print("\nSources used:")
    for i, (doc, meta, dist) in enumerate(hits, start=1):
        print(f"  [{i}] {meta['team']} | {meta['season']} | chunk {meta['chunk']} | distance {dist:.2f}")


if __name__ == "__main__":
    answer(input("Ask a question about the reports: "))