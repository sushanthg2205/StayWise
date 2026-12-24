"""Build StayWise Gold business analytics tables."""

from pathlib import Path
import uuid

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse" / "staywise.duckdb"

GOLD_MODELS = {
    "executive_kpis": """
        WITH booking_kpis AS (
            SELECT
                COUNT(*) AS total_bookings,
                COUNT(DISTINCT guest_id) AS booking_guests,
                COUNT(DISTINCT property_id) AS booked_properties,
                COUNT(*) FILTER (
                    WHERE booking_status = 'Completed'
                ) AS completed_bookings,
                COUNT(*) FILTER (
                    WHERE booking_status = 'Confirmed'
                ) AS confirmed_bookings,
                COUNT(*) FILTER (
                    WHERE booking_status = 'Cancelled'
                ) AS cancelled_bookings,
                COALESCE(SUM(total_amount) FILTER (
                    WHERE booking_status = 'Completed'
                ), 0) AS completed_booking_value,
                ROUND(100.0 * COUNT(*) FILTER (
                    WHERE booking_status = 'Cancelled'
                ) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate
            FROM silver.bookings
        ),
        payment_kpis AS (
            SELECT
                COALESCE(SUM(payment_amount) FILTER (
                    WHERE payment_status = 'Paid'
                ), 0) AS paid_amount,
                ROUND(100.0 * COUNT(*) FILTER (
                    WHERE payment_status = 'Paid'
                ) / NULLIF(COUNT(*), 0), 2) AS payment_success_rate
            FROM silver.payments
        ),
        review_kpis AS (
            SELECT
                COUNT(*) AS total_reviews,
                ROUND(AVG(rating), 2) AS average_rating
            FROM silver.reviews
        ),
        ticket_kpis AS (
            SELECT COUNT(*) AS total_support_tickets
            FROM silver.support_tickets
        )
        SELECT *
        FROM booking_kpis
        CROSS JOIN payment_kpis
        CROSS JOIN review_kpis
        CROSS JOIN ticket_kpis
    """,

    "city_performance": """
        SELECT
            p.city,
            COUNT(*) AS total_bookings,
            COUNT(DISTINCT b.guest_id) AS unique_guests,
            COUNT(DISTINCT b.property_id) AS booked_properties,
            COUNT(*) FILTER (
                WHERE b.booking_status = 'Completed'
            ) AS completed_bookings,
            COUNT(*) FILTER (
                WHERE b.booking_status = 'Cancelled'
            ) AS cancelled_bookings,
            COALESCE(SUM(b.total_amount) FILTER (
                WHERE b.booking_status = 'Completed'
            ), 0) AS completed_booking_value,
            ROUND(100.0 * COUNT(*) FILTER (
                WHERE b.booking_status = 'Cancelled'
            ) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate
        FROM silver.bookings b
        JOIN silver.properties p
            ON b.property_id = p.property_id
        GROUP BY p.city
    """,

    "monthly_booking_trends": """
        SELECT
            DATE_TRUNC('month', booking_date)::DATE AS booking_month,
            COUNT(*) AS total_bookings,
            COUNT(*) FILTER (
                WHERE booking_status = 'Completed'
            ) AS completed_bookings,
            COUNT(*) FILTER (
                WHERE booking_status = 'Confirmed'
            ) AS confirmed_bookings,
            COUNT(*) FILTER (
                WHERE booking_status = 'Cancelled'
            ) AS cancelled_bookings,
            COALESCE(SUM(total_amount) FILTER (
                WHERE booking_status = 'Completed'
            ), 0) AS completed_booking_value,
            ROUND(100.0 * COUNT(*) FILTER (
                WHERE booking_status = 'Cancelled'
            ) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate
        FROM silver.bookings
        GROUP BY 1
    """,

    "property_performance": """
        WITH booking_metrics AS (
            SELECT
                property_id,
                COUNT(*) AS total_bookings,
                COUNT(*) FILTER (
                    WHERE booking_status = 'Completed'
                ) AS completed_bookings,
                COUNT(*) FILTER (
                    WHERE booking_status = 'Cancelled'
                ) AS cancelled_bookings,
                COALESCE(SUM(total_amount) FILTER (
                    WHERE booking_status = 'Completed'
                ), 0) AS completed_booking_value,
                COALESCE(SUM(nights) FILTER (
                    WHERE booking_status = 'Completed'
                ), 0) AS completed_nights
            FROM silver.bookings
            GROUP BY property_id
        ),
        review_metrics AS (
            SELECT
                property_id,
                COUNT(*) AS review_count,
                ROUND(AVG(rating), 2) AS average_rating
            FROM silver.reviews
            GROUP BY property_id
        )
        SELECT
            p.property_id,
            p.property_name,
            p.property_type,
            p.city,
            p.nightly_rate,
            p.max_guests,
            p.is_active,
            COALESCE(b.total_bookings, 0) AS total_bookings,
            COALESCE(b.completed_bookings, 0) AS completed_bookings,
            COALESCE(b.cancelled_bookings, 0) AS cancelled_bookings,
            COALESCE(b.completed_booking_value, 0)
                AS completed_booking_value,
            COALESCE(b.completed_nights, 0) AS completed_nights,
            COALESCE(r.review_count, 0) AS review_count,
            r.average_rating,
            ROUND(
                100.0 * b.cancelled_bookings /
                NULLIF(b.total_bookings, 0), 2
            ) AS cancellation_rate
        FROM silver.properties p
        LEFT JOIN booking_metrics b
            ON p.property_id = b.property_id
        LEFT JOIN review_metrics r
            ON p.property_id = r.property_id
    """,

    "payment_performance": """
        SELECT
            payment_method,
            COUNT(*) AS total_transactions,
            COUNT(*) FILTER (
                WHERE payment_status = 'Paid'
            ) AS paid_transactions,
            COUNT(*) FILTER (
                WHERE payment_status = 'Pending'
            ) AS pending_transactions,
            COUNT(*) FILTER (
                WHERE payment_status = 'Failed'
            ) AS failed_transactions,
            COUNT(*) FILTER (
                WHERE payment_status = 'Refunded'
            ) AS refunded_transactions,
            COALESCE(SUM(payment_amount) FILTER (
                WHERE payment_status = 'Paid'
            ), 0) AS paid_amount,
            ROUND(100.0 * COUNT(*) FILTER (
                WHERE payment_status = 'Paid'
            ) / NULLIF(COUNT(*), 0), 2) AS payment_success_rate
        FROM silver.payments
        GROUP BY payment_method
    """,

    "support_issue_analytics": """
        SELECT
            issue_type,
            priority,
            COUNT(*) AS total_tickets,
            COUNT(*) FILTER (
                WHERE ticket_status = 'Resolved'
            ) AS resolved_tickets,
            ROUND(AVG(resolution_hours) FILTER (
                WHERE ticket_status = 'Resolved'
            ), 2) AS avg_resolved_hours
        FROM silver.support_tickets
        GROUP BY issue_type, priority
    """,

    "guest_activity": """
        SELECT
            g.guest_id,
            g.city,
            COUNT(b.booking_id) AS total_bookings,
            COUNT(b.booking_id) FILTER (
                WHERE b.booking_status = 'Completed'
            ) AS completed_bookings,
            COUNT(b.booking_id) FILTER (
                WHERE b.booking_status = 'Cancelled'
            ) AS cancelled_bookings,
            COALESCE(SUM(b.total_amount) FILTER (
                WHERE b.booking_status = 'Completed'
            ), 0) AS completed_booking_value
        FROM silver.guests g
        LEFT JOIN silver.bookings b
            ON g.guest_id = b.guest_id
        GROUP BY g.guest_id, g.city
    """
}


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    run_id = str(uuid.uuid4())
    con = duckdb.connect(str(DB_PATH))

    print("StayWise Gold transformation started")
    print(f"Run ID: {run_id}")

    try:
        con.execute("BEGIN TRANSACTION")
        con.execute("CREATE SCHEMA IF NOT EXISTS gold")
        con.execute("CREATE SCHEMA IF NOT EXISTS audit")

        con.execute("""
            CREATE TABLE IF NOT EXISTS audit.gold_run_log (
                run_id VARCHAR,
                model_name VARCHAR,
                row_count BIGINT,
                processed_at TIMESTAMPTZ
            )
        """)

        for model, query in GOLD_MODELS.items():
            con.execute(f"""
                CREATE OR REPLACE TABLE gold.{model} AS
                {query}
            """)

            rows = con.execute(
                f"SELECT COUNT(*) FROM gold.{model}"
            ).fetchone()[0]

            con.execute("""
                INSERT INTO audit.gold_run_log
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """, [run_id, model, rows])

            print(f"{model:<26} | {rows:>7,} rows | SUCCESS")

        con.execute("COMMIT")
        print("-" * 65)
        print(f"Gold models created: {len(GOLD_MODELS)}")
        print("Gold transformation completed successfully.")

    except Exception:
        con.execute("ROLLBACK")
        print("Gold transformation failed. Changes rolled back.")
        raise

    finally:
        con.close()


if __name__ == "__main__":
    main()