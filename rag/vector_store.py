import chromadb
from rag.embedding_service import generate_embeddings

# Persistent ChromaDB database
client = chromadb.PersistentClient(path="./chroma_db")


# Create collection
collection = client.get_or_create_collection(
    name="pdf_documents",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(pdf_id, chunks):
    if not chunks:
        raise ValueError("No chunks available to store")
    vectors = generate_embeddings(chunks)
    ids = [f"{pdf_id}_{i}"for i in range(len(chunks))]

    metadatas = [
        {
            "pdf_id": str(pdf_id),
            "chunk_index": i
        }
        for i in range(len(chunks))
    ]

    # Upsert prevents duplicate ID errors
    collection.upsert(
        ids=ids,
        embeddings=vectors.tolist(),
        documents=chunks,
        metadatas=metadatas
    )

    return len(chunks)


def search_chunks(question, pdf_id, top_k=3):

    existing = collection.get(
        where={"pdf_id": str(pdf_id)}
    )

    total_chunks = len(existing["ids"])

    if total_chunks == 0:
        return []

    question_vector = generate_embeddings(
        [question]
    )

    results = collection.query(
        query_embeddings=question_vector.tolist(),
        n_results=min(top_k, total_chunks),
        where={
            "pdf_id": str(pdf_id)
        },
        include=["documents", "metadatas", "distances"]
    )

    documents = results["documents"][0]

    return documents


def delete_pdf_vectors(pdf_id):

    collection.delete(
        where={
            "pdf_id": str(pdf_id)
        }
    )