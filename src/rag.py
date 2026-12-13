import chromadb
from ask_data import call_llm  # reuse the AI helper from your SQL assistant

client = chromadb.PersistentClient(path="data/chroma")
collection = client.get_collection("epl_reports")


def retrieve(question, n=4):
    """Find the n chunks whose meaning is closest to the question."""
    res = collection.query(query_texts=[question], n_results=n)
    return list(zip(res["documents"][0], res["metadatas"][0], res["distances"][0]))


def answer(question, n=4):
    hits = retrieve(question, n)
    context = "\n\n".join(f"[{i}] {doc}" for i, (doc, meta, dist) in enumerate(hits, start=1))

    prompt = f"""Answer the question using ONLY the numbered sources below.
After each fact, add the source number in square brackets, like [1].
If the sources do not contain the answer, reply exactly: I could not find that in the reports.

Sources:
{context}

Question: {question}"""

    reply = call_llm(prompt)
    if reply is None:
        return
    print("\nAnswer:", reply)
    print("\nSources used:")
    for i, (doc, meta, dist) in enumerate(hits, start=1):
        print(f"  [{i}] {meta['team']} | {meta['season']} | chunk {meta['chunk']} | distance {dist:.2f}")


if __name__ == "__main__":
    answer(input("Ask a question about the reports: "))