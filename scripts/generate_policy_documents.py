"""Generate synthetic StayWise guest support policy PDFs."""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
)
from xml.sax.saxutils import escape


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "documents" / "policies"

POLICIES = {
    "cancellation_policy": {
        "title": "Booking Cancellation Policy",
        "sections": [
            (
                "Guest cancellation",
                "Guests who cancel at least 7 days before "
                "check-in are eligible for a full refund."
            ),
            (
                "Late cancellation",
                "Guests cancelling between 48 hours and "
                "7 days before check-in are eligible for "
                "a 50 percent refund."
            ),
            (
                "Last-minute cancellation",
                "Cancellations less than 48 hours before "
                "check-in are not eligible for a refund "
                "under the standard policy."
            ),
            (
                "Host cancellation",
                "If the host cancels a confirmed booking, "
                "the guest is eligible for a full refund."
            ),
        ],
    },

    "refund_policy": {
        "title": "Refund Processing Policy",
        "sections": [
            (
                "Refund timeline",
                "Approved refunds are normally processed "
                "within 5 to 10 business days."
            ),
            (
                "Refund method",
                "Refunds are returned to the original "
                "payment method."
            ),
            (
                "Delayed refunds",
                "If a refund has not arrived after 10 "
                "business days, contact guest support."
            ),
        ],
    },

    "checkin_checkout_policy": {
        "title": "Check-in and Check-out Policy",
        "sections": [
            (
                "Standard check-in",
                "Standard check-in begins at 2:00 PM "
                "local property time."
            ),
            (
                "Standard check-out",
                "Standard check-out is by 11:00 AM "
                "local property time."
            ),
            (
                "Early check-in",
                "Early check-in requires host approval "
                "and depends on property availability."
            ),
            (
                "Late check-out",
                "Guests must request late check-out "
                "from the host before departure."
            ),
        ],
    },

    "pet_policy": {
        "title": "Pet Accommodation Policy",
        "sections": [
            (
                "Pet eligibility",
                "Pets are permitted only at properties "
                "explicitly marked as pet-friendly."
            ),
            (
                "Host approval",
                "Guests must confirm pet arrangements "
                "with the host before arrival."
            ),
            (
                "Additional charges",
                "Pet fees may vary by property and "
                "must be confirmed with the host."
            ),
        ],
    },

    "payment_support_policy": {
        "title": "Payment Support Policy",
        "sections": [
            (
                "Failed payments",
                "If a payment fails, verify the payment "
                "details and retry once."
            ),
            (
                "Pending payments",
                "If a payment remains pending, contact "
                "support before making another payment."
            ),
            (
                "Duplicate charges",
                "Report suspected duplicate charges to "
                "support with the booking reference."
            ),
        ],
    },

    "property_issue_policy": {
        "title": "Property Issue Resolution Policy",
        "sections": [
            (
                "Property access",
                "If property access fails, contact the "
                "host and then guest support."
            ),
            (
                "Cleanliness complaints",
                "Report cleanliness issues to support "
                "with relevant evidence."
            ),
            (
                "Urgent safety issues",
                "For immediate danger, contact local "
                "emergency services first."
            ),
        ],
    },

    "guest_support_policy": {
        "title": "Guest Support and Escalation Policy",
        "sections": [
            (
                "Support requests",
                "Support can assist with booking, "
                "payment, refund and property issues."
            ),
            (
                "Escalation",
                "Unresolved payment disputes and "
                "urgent property issues should be "
                "escalated to a human support agent."
            ),
            (
                "Booking verification",
                "Booking-specific requests require "
                "a valid booking reference and "
                "appropriate guest verification."
            ),
            (
                "Agent limitations",
                "The support assistant must not claim "
                "a refund or cancellation has been "
                "completed without system confirmation."
            ),
        ],
    },
}


def generate_pdf(filename, policy):
    path = OUTPUT_DIR / f"{filename}.pdf"

    styles = getSampleStyleSheet()

    document = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50,
    )

    content = [
        Paragraph(
            "StayWise - Guest Support Knowledge Base",
            styles["Title"],
        ),
        Spacer(1, 12),
        Paragraph(
            escape(policy["title"]),
            styles["Heading1"],
        ),
        Spacer(1, 10),
    ]

    for heading, body in policy["sections"]:
        content.append(
            Paragraph(
                escape(heading),
                styles["Heading2"],
            )
        )

        content.append(
            Paragraph(
                escape(body),
                styles["BodyText"],
            )
        )

        content.append(Spacer(1, 12))

    document.build(content)

    print(f"Created: {path.name}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("StayWise policy document generation started")

    for filename, policy in POLICIES.items():
        generate_pdf(filename, policy)

    print(f"\nTotal documents: {len(POLICIES)}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()