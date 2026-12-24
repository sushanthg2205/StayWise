"""Run example guest questions against the policy index."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.rag.policy_retriever import PolicyRetriever


QUESTIONS = [
    "What is the cancellation and refund policy?",
    "How long does a refund take?",
    "Can I bring my pet to the property?",
    "What time is check-in and check-out?",
    "What should I do if my payment fails?",
    "What happens if my host cancels my booking?",
    "How do I report a property access issue?",
]


def main():
    print("Loading StayWise policy retriever...")

    retriever = PolicyRetriever()

    for question in QUESTIONS:
        print("\n" + "=" * 70)
        print(f"QUESTION: {question}")
        print("=" * 70)

        results = retriever.retrieve(question, top_k=3)

        for rank, result in enumerate(results, start=1):
            print(f"\nRank: {rank}")
            print(f"Source: {result['source']}")
            print(f"Page: {result['page']}")
            print(f"Similarity: {result['similarity']:.4f}")
            print(f"Text: {result['text']}")

    print("\nRetrieval evaluation completed.")


if __name__ == "__main__":
    main()