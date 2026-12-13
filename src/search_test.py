import chromadb

client = chromadb.PersistentClient(path="data/chroma")
collection = client.get_collection("epl_reports")

question = input("Search the reports: ")
results = collection.query(query_texts=[question], n_results=4)

for doc, meta, dist in zip(results["documents"][0], results["metadatas"][0], results["distances"][0]):
    print(f"\n--- {meta['team']} | {meta['season']} | chunk {meta['chunk']} | distance {dist:.2f} (smaller = closer)")
    print(doc)