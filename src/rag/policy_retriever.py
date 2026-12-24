"""Semantic retrieval for StayWise policy documents."""

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INDEX_DIR = PROJECT_ROOT / "data" / "search" / "faiss_index"


class PolicyRetriever:
    def __init__(self, index_dir=INDEX_DIR):
        index_dir = Path(index_dir)

        index_path = index_dir / "policies.index"
        metadata_path = index_dir / "metadata.json"

        if not index_path.exists() or not metadata_path.exists():
            raise FileNotFoundError(
                "Policy index missing. Run build_policy_index.py first."
            )

        self.index = faiss.read_index(str(index_path))

        with metadata_path.open("r", encoding="utf-8") as file:
            metadata = json.load(file)

        self.documents = metadata["documents"]
        self.model_name = metadata["model_name"]

        if self.index.ntotal != len(self.documents):
            raise ValueError("FAISS and metadata counts do not match.")

        if self.index.d != metadata["dimension"]:
            raise ValueError("FAISS and metadata dimensions do not match.")

        self.model = SentenceTransformer(self.model_name)

        if self.model.get_embedding_dimension() != self.index.d:
            raise ValueError("Embedding model dimension mismatch.")

    def retrieve(self, question, top_k=3):
        """Return the most similar policy chunks."""

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if self.index.ntotal == 0:
            return []

        query_vector = self.model.encode(
            [question.strip()],
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        query_vector = np.ascontiguousarray(
            query_vector, dtype=np.float32
        )

        k = min(top_k, self.index.ntotal)

        scores, indices = self.index.search(query_vector, k)

        results = []

        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue

            doc = self.documents[int(idx)]

            results.append({
                "chunk_id": doc["chunk_id"],
                "source": doc["source"],
                "page": doc["page"],
                "text": doc["text"],
                "similarity": float(score),
            })

        return results