import json
import re
import chromadb


def chunk_text(text, max_words=60, overlap_sentences=1):
    """Split text into small pieces made of whole sentences, with a little overlap."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks, current = [], []
    for s in sentences:
        if current and len(" ".join(current + [s]).split()) > max_words:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
        current.append(s)
    if current:
        chunks.append(" ".join(current))
    return chunks


with open("data/reports.json", encoding="utf-8") as f:
    reports = json.load(f)

ids, documents, metadatas = [], [], []
for r in reports:
    for i, chunk in enumerate(chunk_text(r["text"])):
        ids.append(f"{r['id']}-chunk{i}")
        documents.append(chunk)
        metadatas.append({**r["metadata"], "chunk": i})

print(f"{len(reports)} reports became {len(documents)} chunks")

# Chroma turns each chunk into an embedding automatically and stores it on disk
client = chromadb.PersistentClient(path="data/chroma")
try:
    client.delete_collection("epl_reports")  # start fresh each time
except Exception:
    pass
collection = client.create_collection(name="epl_reports")
collection.add(ids=ids, documents=documents, metadatas=metadatas)

print("Stored", collection.count(), "chunks in data/chroma")