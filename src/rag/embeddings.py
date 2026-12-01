from functools import lru_cache


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the SentenceTransformer embedding model lazily on first use."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("all-MiniLM-L6-v2")


def create_embeddings(chunks):
    """Encode text chunks into vector embeddings."""
    model = get_embedding_model()
    embeddings = model.encode(chunks)
    return embeddings.tolist()