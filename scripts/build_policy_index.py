"""Extract policy PDFs, chunk text and build a FAISS index."""

import json
from pathlib import Path

import faiss
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parents[1]

POLICY_DIR = PROJECT_ROOT / "documents" / "policies"
INDEX_DIR = PROJECT_ROOT / "data" / "search" / "faiss_index"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 80
CHUNK_OVERLAP = 15


def chunk_text(text, chunk_size=CHUNK_SIZE,
               overlap=CHUNK_OVERLAP):
    """Split text into overlapping word-based chunks."""

    if not 0 <= overlap < chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))

        if end == len(words):
            break

        start = end - overlap

    return chunks


def extract_documents():
    """Extract PDF text and attach source metadata."""

    documents = []
    pdf_files = sorted(POLICY_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No policy PDFs found in {POLICY_DIR}"
        )

    for pdf_path in pdf_files:
        reader = PdfReader(str(pdf_path))
        document_chunks = 0

        for page_number, page in enumerate(
            reader.pages, start=1
        ):
            text = page.extract_text() or ""

            for chunk in chunk_text(text):
                documents.append({
                    "chunk_id": len(documents),
                    "source": pdf_path.name,
                    "page": page_number,
                    "text": chunk,
                })

                document_chunks += 1

        print(
            f"{pdf_path.name:<35} | "
            f"{document_chunks} chunks"
        )

    if not documents:
        raise ValueError("No extractable text found in PDFs")

    return documents


def build_index(documents):
    """Generate normalized embeddings and save FAISS index."""

    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    texts = [doc["text"] for doc in documents]

    print("Generating embeddings...")

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    embeddings = np.ascontiguousarray(
        embeddings, dtype=np.float32
    )

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    index_path = INDEX_DIR / "policies.index"
    metadata_path = INDEX_DIR / "metadata.json"

    faiss.write_index(index, str(index_path))

    metadata = {
        "model_name": MODEL_NAME,
        "dimension": dimension,
        "documents": documents,
    }

    with metadata_path.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(metadata, file, indent=2, ensure_ascii=False)

    print("\n--- Index summary ---")
    print(f"Total chunks: {len(documents)}")
    print(f"Embedding dimension: {dimension}")
    print(f"FAISS vectors: {index.ntotal}")
    print(f"Index saved: {index_path}")
    print(f"Metadata saved: {metadata_path}")


def main():
    print("StayWise policy indexing started\n")

    documents = extract_documents()
    build_index(documents)

    print("\nPolicy indexing completed successfully")


if __name__ == "__main__":
    main()