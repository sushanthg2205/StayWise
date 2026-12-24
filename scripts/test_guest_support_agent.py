"""End-to-end demonstration of the StayWise support agent."""

import sys
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from agent.guest_support_agent import GuestSupportAgent


DATABASE_PATH = (
    PROJECT_ROOT / "data" / "warehouse" / "staywise.duckdb"
)


QUESTIONS = [
    "What is the cancellation policy?",
    "How long does a refund take?",
    "Can I bring my pet?",
    "What time is check-in and check-out?",
    "What should I do if my payment fails?",
    "How do I report a property access issue?",
    "What is my booking status?",
    "What is my payment status?"
]


def display_response(question, response):
    print("\n" + "=" * 70)
    print("QUESTION:", question)
    print("INTENT:", response["intent"])
    print("-" * 70)
    print("ANSWER:")
    print(response["answer"])

    print("\nESCALATION:", response["escalation"])

    if response["sources"]:
        print("\nSOURCES:")

        for source in response["sources"]:
            print(source)


def get_demo_booking():
    """Select a synthetic booking for local testing only."""

    with duckdb.connect(
        str(DATABASE_PATH),
        read_only=True
    ) as conn:

        row = conn.execute(
            """
            SELECT booking_id, guest_id
            FROM silver.bookings
            ORDER BY booking_id
            LIMIT 1
            """
        ).fetchone()

    return row


def main():
    print("StayWise Guest Support Agent")
    print("Loading policy retriever...")

    agent = GuestSupportAgent()

    for question in QUESTIONS:
        response = agent.respond(question)
        display_response(question, response)

    demo_booking = get_demo_booking()

    if demo_booking:
        booking_id, guest_id = demo_booking

        print("\n" + "=" * 70)
        print("LOCAL SYNTHETIC IDENTITY DEMO")
        print("=" * 70)

        for question in [
            "What is my booking status?",
            "What is my payment status?"
        ]:
            response = agent.respond(
                question,
                booking_id=booking_id,
                verified_guest_id=guest_id
            )

            display_response(question, response)

    print("\nAgent demonstration completed.")


if __name__ == "__main__":
    main()