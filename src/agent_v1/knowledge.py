"""Knowledge base: ChromaDB store for FAQ."""

import json
import os
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions


def get_store(persist_dir: str = "./chroma_data"):
    """Get or create ChromaDB collection."""
    client = chromadb.PersistentClient(path=persist_dir)
    ef = embedding_functions.DefaultEmbeddingFunction()
    collection = client.get_or_create_collection(
        name="lamoda_faq",
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )
    return collection


def load_faq(collection, faq_path: str | None = None):
    """Load FAQ from JSON into ChromaDB. Skip if already loaded."""
    if collection.count() > 0:
        return collection.count()

    if faq_path is None:
        faq_path = str(Path(__file__).parent / "data" / "faq.json")

    with open(faq_path, "r", encoding="utf-8") as f:
        faq_items = json.load(f)

    ids = []
    documents = []
    metadatas = []

    for i, item in enumerate(faq_items):
        ids.append(f"faq_{i}")
        documents.append(f"Вопрос: {item['question']}\nОтвет: {item['answer']}")
        metadatas.append({"category": item["category"], "source": "lamoda.ru"})

    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    return len(ids)


def search_faq(collection, query: str, top_k: int = 3) -> list[dict]:
    """Search FAQ by semantic similarity."""
    results = collection.query(query_texts=[query], n_results=top_k)

    found = []
    for i in range(len(results["ids"][0])):
        found.append({
            "id": results["ids"][0][i],
            "text": results["documents"][0][i],
            "category": results["metadatas"][0][i]["category"],
            "distance": results["distances"][0][i],
        })
    return found
