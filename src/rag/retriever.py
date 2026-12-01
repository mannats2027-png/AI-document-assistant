from src.rag.embeddings import get_embedding_model
from src.rag.vector_store import get_collection


def retrieve_documents(query, n_results=2):
    """Query ChromaDB for the top relevant chunks, guarding empty collections."""
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return {"documents": [[]], "metadatas": [[]]}

    model = get_embedding_model()
    query_embedding = model.encode([query])[0]

    return collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=min(n_results, count),
    )