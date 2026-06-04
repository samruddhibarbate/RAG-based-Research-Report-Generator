import uuid
import chromadb
from sentence_transformers import SentenceTransformer

# Load embedding model once
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Initialize ChromaDB in-memory client for simple, lightweight operation.
# We will expose a reset mechanism to clear data between different report runs.
client = chromadb.Client()
collection = client.get_or_create_collection(name="research_docs")


def clear_database():
    """
    Clear the database by deleting and recreating the collection.
    """
    global collection
    try:
        client.delete_collection(name="research_docs")
    except Exception:
        pass
    collection = client.get_or_create_collection(name="research_docs")


def index_documents(chunks):
    """
    Index a list of chunks, where each chunk is a dict containing
    text, page_num, and source.
    """
    if not chunks:
        return

    texts = [chunk["text"] for chunk in chunks]
    embeddings = model.encode(texts).tolist()
    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [
        {
            "source": chunk["source"],
            "page_num": chunk["page_num"]
        }
        for chunk in chunks
    ]

    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )


def retrieve(query, top_k=8):
    """
    Query the collection and return a list of dictionaries with text, page_num, and source.
    """
    query_embedding = model.encode([query])[0].tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    retrieved = []
    if results and "documents" in results and results["documents"] and len(results["documents"]) > 0:
        documents = results["documents"][0]
        metadatas = results["metadatas"][0] if "metadatas" in results and len(results["metadatas"]) > 0 else [{} for _ in documents]
        
        for doc, meta in zip(documents, metadatas):
            retrieved.append({
                "text": doc,
                "source": meta.get("source", "Unknown"),
                "page_num": meta.get("page_num", 1)
            })

    return retrieved