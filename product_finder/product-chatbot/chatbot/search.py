"""SBERT embeddings stored in a FAISS index."""
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from .data import to_text


class SemanticIndex:
    def __init__(self, products, model_name="sentence-transformers/all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
        vectors = self._encode([to_text(p) for p in products])
        # Inner product of normalised vectors = cosine similarity
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def _encode(self, texts):
        return np.asarray(self.model.encode(texts, normalize_embeddings=True), dtype="float32")

    def scores(self, query):
        """Return {product position: similarity} for every product."""
        sims, ids = self.index.search(self._encode([query]), self.index.ntotal)
        return {int(i): float(s) for i, s in zip(ids[0], sims[0])}
