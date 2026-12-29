"""Local embeddings with SentenceTransformers."""
from functools import lru_cache

from sentence_transformers import SentenceTransformer

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def model():
    return SentenceTransformer(MODEL)


def embed_documents(texts):
    return model().encode(texts, batch_size=32, normalize_embeddings=True)


def embed_query(query):
    return model().encode([QUERY_PREFIX + query], normalize_embeddings=True)
