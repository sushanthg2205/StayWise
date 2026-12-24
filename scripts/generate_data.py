"""Generate reproducible synthetic StayWise marketplace data."""

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

SEED = 42
rng = random.Random(SEED)
fake = Faker()
Faker.seed(SEED)

START_DATE = date(2024, 1, 1)
END_DATE = date(2025, 12, 31)

CITIES = [
    "Goa",
    "Mumbai",
    "Bengaluru",
    "Hyderabad",
    "Jaipur",
    "Manali",
    "Kochi",
    "Udaipur",
    "Pune",
    "Shimla",
]

PROPERTY_TYPES = [
    "Apartment",
    "Villa",
    "Cottage",
    "Resort",
    "Private Room",
]

AMENITIES = [
    "WiFi",
    "Kitchen",
    "Air Conditioning",
    "Parking",
    "Swimming Pool",
    "Washing Machine",
    "TV",
    "Balcony",
]

BOOKING_STATUSES = [
    "Completed",
    "Confirmed",
    "Cancelled",
]

PAYMENT_METHODS = [
    "UPI",
    "Credit Card",
    "Debit Card",
    "Net Banking",
]

ISSUE_TYPES = [
    "Check-in issue",
    "Refund request",
    "WiFi not working",
    "Cleanliness issue",
    "Property mismatch",
    "Payment issue",
    "Host communication",
    "Booking modification",
]

REVIEW_TEXT = {
    1: "Very disappointing stay. Several issues were unresolved.",
    2: "The stay did not meet expectations.",
    3: "An average stay with a few areas for improvement.",
    4: "Good property and a comfortable experience.",
    5: "Excellent stay, clean property and helpful host.",
}


def random_date(start, end):
    days = (end - start).days
    return start + timedelta(days=rng.randint(0, days))


def save_dataset(name, records):
    df = pd.DataFrame(records)
    path = RAW_DIR / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"{name:20} | {len(df):>7,} rows | {path.name}")


def generate_guests():
    guests = []

    for i in range(1, 10001):
        guests.append({
            "guest_id": f"G{i:06d}",
            "guest_name": fake.name(),
            "email": f"guest{i}@example.com",
            "city": rng.choice(CITIES),
            "country": "India",
            "signup_date": random_date(
                date(2022, 1, 1),
                date(2023, 12, 31),
            ),
        })

    return guests


def generate_hosts():
    hosts = []

    for i in range(1, 1001):
        hosts.append({
            "host_id": f"H{i:05d}",
            "host_name": fake.name(),
            "email": f"host{i}@example.com",
            "city": rng.choice(CITIES),
            "host_since": random_date(
                date(2020, 1, 1),
                date(2023, 12, 31),
            ),
            "is_verified": rng.random() < 0.85,
        })

    return hosts


def generate_properties(hosts):
    properties = []

    for i in range(1, 2001):
        host = hosts[(i - 1) % len(hosts)]
        property_type = rng.choice(PROPERTY_TYPES)

        properties.append({
            "property_id": f"P{i:06d}",
            "host_id": host["host_id"],
            "property_name": f"StayWise {property_type} {i}",
            "property_type": property_type,
            "city": host["city"],
            "nightly_rate": rng.randint(1500, 18000),
            "max_guests": rng.randint(1, 8),
            "amenities": "|".join(
                rng.sample(AMENITIES, rng.randint(2, 6))
            ),
            "is_active": True,
        })

    return properties


def generate_bookings(guests, properties):
    bookings = []

    for i in range(1, 50001):
        guest = rng.choice(guests)
        prop = rng.choice(properties)

        check_in = random_date(
            START_DATE,
            END_DATE - timedelta(days=14),
        )

        nights = rng.randint(1, 14)
        check_out = check_in + timedelta(days=nights)
        guest_count = rng.randint(1, prop["max_guests"])

        status = rng.choices(
            BOOKING_STATUSES,
            weights=[80, 10, 10],
            k=1,
        )[0]

        total_amount = prop["nightly_rate"] * nights

        bookings.append({
            "booking_id": f"B{i:07d}",
            "guest_id": guest["guest_id"],
            "property_id": prop["property_id"],
            "booking_date": check_in - timedelta(
                days=rng.randint(1, 30)
            ),
            "check_in_date": check_in,
            "check_out_date": check_out,
            "nights": nights,
            "guest_count": guest_count,
            "booking_status": status,
            "total_amount": total_amount,
            "currency": "INR",
        })

    return bookings


def generate_payments(bookings):
    payments = []

    for i, booking in enumerate(bookings, start=1):
        if booking["booking_status"] == "Cancelled":
            status = rng.choice(["Refunded", "Failed"])
        else:
            status = rng.choices(
                ["Paid", "Pending", "Failed"],
                weights=[95, 3, 2],
                k=1,
            )[0]

        payments.append({
            "payment_id": f"PAY{i:07d}",
            "booking_id": booking["booking_id"],
            "payment_date": booking["booking_date"],
            "payment_method": rng.choice(PAYMENT_METHODS),
            "payment_amount": booking["total_amount"],
            "payment_status": status,
            "currency": "INR",
        })

    return payments


def generate_reviews(bookings):
    completed = [
        b for b in bookings
        if b["booking_status"] == "Completed"
    ]

    selected = rng.sample(completed, 20000)
    reviews = []

    for i, booking in enumerate(selected, start=1):
        rating = rng.choices(
            [1, 2, 3, 4, 5],
            weights=[3, 5, 12, 35, 45],
            k=1,
        )[0]

        reviews.append({
            "review_id": f"R{i:07d}",
            "booking_id": booking["booking_id"],
            "guest_id": booking["guest_id"],
            "property_id": booking["property_id"],
            "rating": rating,
            "review_text": REVIEW_TEXT[rating],
            "review_date": (
                booking["check_out_date"]
                + timedelta(days=rng.randint(0, 7))
            ),
        })

    return reviews


def generate_support_tickets(bookings):
    tickets = []

    for i in range(1, 15001):
        booking = rng.choice(bookings)
        issue = rng.choice(ISSUE_TYPES)

        status = rng.choices(
            ["Open", "In Progress", "Resolved"],
            weights=[15, 20, 65],
            k=1,
        )[0]

        created_at = booking["booking_date"] + timedelta(
            days=rng.randint(0, 5)
        )

        resolution_hours = (
            rng.randint(1, 72)
            if status == "Resolved"
            else None
        )

        tickets.append({
            "ticket_id": f"T{i:07d}",
            "booking_id": booking["booking_id"],
            "guest_id": booking["guest_id"],
            "issue_type": issue,
            "priority": rng.choice(["Low", "Medium", "High"]),
            "ticket_status": status,
            "created_date": created_at,
            "resolution_hours": resolution_hours,
            "description": (
                f"Guest reported a {issue.lower()} "
                f"for booking {booking['booking_id']}."
            ),
        })

    return tickets


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating StayWise synthetic datasets...")
    print("-" * 65)

    guests = generate_guests()
    hosts = generate_hosts()
    properties = generate_properties(hosts)
    bookings = generate_bookings(guests, properties)
    payments = generate_payments(bookings)
    reviews = generate_reviews(bookings)
    tickets = generate_support_tickets(bookings)

    save_dataset("guests", guests)
    save_dataset("hosts", hosts)
    save_dataset("properties", properties)
    save_dataset("bookings", bookings)
    save_dataset("payments", payments)
    save_dataset("reviews", reviews)
    save_dataset("support_tickets", tickets)

    print("-" * 65)
    print("All datasets generated successfully.")


if __name__ == "__main__":
    main()