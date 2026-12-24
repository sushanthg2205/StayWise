"""StayWise read-only guest support agent."""

from pathlib import Path

import duckdb

from src.rag.policy_retriever import PolicyRetriever


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATABASE_PATH = (
    PROJECT_ROOT / "data" / "warehouse" / "staywise.duckdb"
)


class GuestSupportAgent:

    POLICY_FILES = {
        "cancellation": "cancellation_policy.pdf",
        "refund": "refund_policy.pdf",
        "pet": "pet_policy.pdf",
        "checkin_checkout": "checkin_checkout_policy.pdf",
        "payment_policy": "payment_support_policy.pdf",
        "property_issue": "property_issue_policy.pdf",
    }

    def __init__(self):
        self.retriever = PolicyRetriever()

    def detect_intent(self, question):
        q = question.lower().strip()

        if any(word in q for word in [
            "immediate danger", "emergency", "unsafe"
        ]):
            return "urgent_support"

        # General payment guidance is different from
        # a request to access a specific payment record.
        if any(word in q for word in [
            "payment fails", "payment failed",
            "failed payment", "payment failure",
            "duplicate charge", "charged twice",
            "payment declined"
        ]):
            return "payment_policy"

        if any(word in q for word in [
            "my payment status", "payment status",
            "my transaction status"
        ]):
            return "payment_lookup"

        if any(word in q for word in [
            "my booking status", "booking status",
            "my reservation status", "reservation status",
            "my booking details"
        ]):
            return "booking_lookup"

        if any(word in q for word in [
            "cancel", "cancellation"
        ]):
            return "cancellation"

        if any(word in q for word in [
            "refund", "money back"
        ]):
            return "refund"

        if any(word in q for word in [
            "pet", "dog", "cat"
        ]):
            return "pet"

        if any(word in q for word in [
            "check-in", "check in",
            "check-out", "check out"
        ]):
            return "checkin_checkout"

        if any(word in q for word in [
            "payment", "charged", "transaction"
        ]):
            return "payment_policy"

        if any(word in q for word in [
            "access", "cleanliness", "property issue"
        ]):
            return "property_issue"

        return "general_policy"

    def retrieve_policy(self, question, intent):
        """Retrieve evidence and include all chunks
        from the matching policy document.
        """

        results = self.retriever.retrieve(
            question,
            top_k=8
        )

        target = self.POLICY_FILES.get(intent)

        if target:
            matched = [
                result for result in results
                if Path(result["source"]).name.lower()
                == target.lower()
            ]

            if matched:
                return sorted(
                    matched,
                    key=lambda r: (
                        r["page"],
                        r["chunk_id"]
                    )
                )

            return []

        return []

    def lookup_booking(self, booking_id, verified_guest_id):
        if not booking_id or not verified_guest_id:
            return None

        with duckdb.connect(
            str(DATABASE_PATH),
            read_only=True
        ) as conn:

            row = conn.execute(
                """
                SELECT
                    booking_id,
                    booking_status,
                    check_in_date,
                    check_out_date,
                    total_amount,
                    currency
                FROM silver.bookings
                WHERE booking_id = ?
                  AND guest_id = ?
                """,
                [booking_id, verified_guest_id]
            ).fetchone()

        if row is None:
            return None

        return {
            "booking_id": row[0],
            "booking_status": row[1],
            "check_in_date": str(row[2]),
            "check_out_date": str(row[3]),
            "total_amount": float(row[4]),
            "currency": row[5]
        }

    def lookup_payments(self, booking_id, verified_guest_id):
        if not booking_id or not verified_guest_id:
            return []

        with duckdb.connect(
            str(DATABASE_PATH),
            read_only=True
        ) as conn:

            rows = conn.execute(
                """
                SELECT
                    p.payment_status,
                    p.payment_amount,
                    p.currency
                FROM silver.payments p
                INNER JOIN silver.bookings b
                    ON p.booking_id = b.booking_id
                WHERE b.booking_id = ?
                  AND b.guest_id = ?
                """,
                [booking_id, verified_guest_id]
            ).fetchall()

        return [
            {
                "payment_status": row[0],
                "payment_amount": float(row[1]),
                "currency": row[2]
            }
            for row in rows
        ]

    def respond(
        self,
        question,
        booking_id=None,
        verified_guest_id=None
    ):
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        intent = self.detect_intent(question)

        response = {
            "intent": intent,
            "answer": "",
            "sources": [],
            "escalation": False,
            "data": None
        }

        if intent == "urgent_support":
            response["answer"] = (
                "If you are in immediate danger, contact "
                "local emergency services. Contact StayWise "
                "support when it is safe to do so."
            )
            response["escalation"] = True
            return response

        if intent in ["booking_lookup", "payment_lookup"]:

            if not booking_id or not verified_guest_id:
                response["answer"] = (
                    "Please complete guest verification "
                    "and provide your booking reference "
                    "before accessing booking details."
                )
                return response

            booking = self.lookup_booking(
                booking_id,
                verified_guest_id
            )

            if booking is None:
                response["answer"] = (
                    "We could not find a booking "
                    "available to the verified guest."
                )
                return response

            if intent == "booking_lookup":
                response["answer"] = (
                    f"Your booking status is "
                    f"{booking['booking_status']}. "
                    f"Check-in: {booking['check_in_date']}. "
                    f"Check-out: {booking['check_out_date']}."
                )
                response["data"] = booking

            else:
                payments = self.lookup_payments(
                    booking_id,
                    verified_guest_id
                )

                if payments:
                    statuses = ", ".join(
                        str(p["payment_status"])
                        for p in payments
                    )
                    response["answer"] = (
                        f"Recorded payment status: {statuses}."
                    )
                else:
                    response["answer"] = (
                        "No payment records were found "
                        "for this booking."
                    )

                response["data"] = payments

            response["sources"] = [{
                "source": "DuckDB silver warehouse",
                "type": "structured_data"
            }]

            return response

        results = self.retrieve_policy(question, intent)

        if not results:
            response["answer"] = (
                "I could not find relevant policy evidence. "
                "Please contact guest support."
            )
            response["escalation"] = True
            return response

        response["answer"] = (
            "According to the StayWise policy:\n\n"
            + "\n\n".join(
                result["text"] for result in results
            )
        )

        response["sources"] = [
            {
                "source": result["source"],
                "page": result["page"],
                "chunk_id": result["chunk_id"],
                "similarity": round(
                    result["similarity"], 4
                )
            }
            for result in results
        ]

        if intent == "property_issue":
            response["escalation"] = True

        return response