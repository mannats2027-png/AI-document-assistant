from functools import lru_cache


@lru_cache(maxsize=1)
def get_collection():
    """Return the persistent ChromaDB collection, initializing lazily."""
    import chromadb

    client = chromadb.PersistentClient(path="data/chroma_db")
    return client.get_or_create_collection(name="company_policy")


def store_documents(chunks, embeddings, sources):
    """Upsert document chunks into ChromaDB after clearing stale source chunks."""
    if len(chunks) != len(embeddings):
        raise ValueError(
            f"Mismatch: {len(chunks)} chunks but {len(embeddings)} embeddings"
        )

    if len(chunks) != len(sources):
        raise ValueError(
            f"Mismatch: {len(chunks)} chunks but {len(sources)} sources"
        )

    collection = get_collection()

    # Remove old chunks for re-indexed files so shrunk documents don't leave stale entries.
    unique_sources = list(set(sources))
    if unique_sources:
        collection.delete(where={"source": {"$in": unique_sources}})

    ids = [f"{sources[i]}_{i}" for i in range(len(chunks))]
    metadatas = [{"source": sources[i]} for i in range(len(chunks))]

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    return collection