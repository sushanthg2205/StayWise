"""Transform StayWise Bronze data into validated Silver tables."""

from pathlib import Path
import uuid

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse" / "staywise.duckdb"

# Process parent tables before dependent tables.
CONFIG = {
    "guests": {
        "pk": "guest_id",
        "types": {"signup_date": "DATE"},
        "rules": [
            ("signup_date IS NULL", "Invalid signup date"),
        ],
        "refs": [],
    },
    "hosts": {
        "pk": "host_id",
        "types": {
            "host_since": "DATE",
            "is_verified": "BOOLEAN",
        },
        "rules": [
            ("host_since IS NULL", "Invalid host date"),
            ("is_verified IS NULL", "Invalid verification flag"),
        ],
        "refs": [],
    },
    "properties": {
        "pk": "property_id",
        "types": {
            "nightly_rate": "DECIMAL(12,2)",
            "max_guests": "INTEGER",
            "is_active": "BOOLEAN",
        },
        "rules": [
            ("nightly_rate IS NULL OR nightly_rate <= 0",
             "Invalid nightly rate"),
            ("max_guests IS NULL OR max_guests <= 0",
             "Invalid maximum guests"),
            ("is_active IS NULL", "Invalid active flag"),
        ],
        "refs": [("host_id", "hosts", "host_id")],
    },
    "bookings": {
        "pk": "booking_id",
        "types": {
            "booking_date": "DATE",
            "check_in_date": "DATE",
            "check_out_date": "DATE",
            "nights": "INTEGER",
            "guest_count": "INTEGER",
            "total_amount": "DECIMAL(14,2)",
        },
        "rules": [
            ("booking_date IS NULL OR check_in_date IS NULL "
             "OR check_out_date IS NULL", "Invalid booking dates"),
            ("check_out_date <= check_in_date",
             "Invalid stay dates"),
            ("booking_date > check_in_date",
             "Booking date after check-in"),
            ("nights IS NULL OR nights <= 0 OR "
             "nights <> date_diff('day', check_in_date, check_out_date)",
             "Invalid nights"),
            ("guest_count IS NULL OR guest_count <= 0",
             "Invalid guest count"),
            ("total_amount IS NULL OR total_amount <= 0",
             "Invalid booking amount"),
            ("booking_status IS NULL OR booking_status NOT IN "
             "('Completed','Confirmed','Cancelled')",
             "Invalid booking status"),
            ("currency IS NULL OR currency <> 'INR'",
             "Invalid currency"),
        ],
        "refs": [
            ("guest_id", "guests", "guest_id"),
            ("property_id", "properties", "property_id"),
        ],
    },
    "payments": {
        "pk": "payment_id",
        "types": {
            "payment_date": "DATE",
            "payment_amount": "DECIMAL(14,2)",
        },
        "rules": [
            ("payment_date IS NULL", "Invalid payment date"),
            ("payment_amount IS NULL OR payment_amount <= 0",
             "Invalid payment amount"),
            ("payment_status IS NULL OR payment_status NOT IN "
             "('Paid','Pending','Failed','Refunded')",
             "Invalid payment status"),
            ("currency IS NULL OR currency <> 'INR'",
             "Invalid currency"),
        ],
        "refs": [("booking_id", "bookings", "booking_id")],
    },
    "reviews": {
        "pk": "review_id",
        "types": {
            "rating": "INTEGER",
            "review_date": "DATE",
        },
        "rules": [
            ("rating IS NULL OR rating NOT BETWEEN 1 AND 5",
             "Invalid rating"),
            ("review_date IS NULL", "Invalid review date"),
        ],
        "refs": [
            ("booking_id", "bookings", "booking_id"),
            ("guest_id", "guests", "guest_id"),
            ("property_id", "properties", "property_id"),
        ],
    },
    "support_tickets": {
        "pk": "ticket_id",
        "types": {
            "created_date": "DATE",
            "resolution_hours": "DOUBLE",
        },
        "rules": [
            ("created_date IS NULL", "Invalid ticket date"),
            ("resolution_hours < 0", "Negative resolution hours"),
            ("priority IS NULL OR priority NOT IN ('Low','Medium','High')",
             "Invalid priority"),
        ],
        "refs": [
            ("booking_id", "bookings", "booking_id"),
            ("guest_id", "guests", "guest_id"),
        ],
    },
}


def transform():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Warehouse not found: {DB_PATH}")

    run_id = str(uuid.uuid4())
    con = duckdb.connect(str(DB_PATH))

    print("StayWise Silver transformation started")
    print(f"Run ID: {run_id}")

    try:
        con.execute("BEGIN TRANSACTION")
        con.execute("CREATE SCHEMA IF NOT EXISTS silver")
        con.execute("CREATE SCHEMA IF NOT EXISTS quarantine")
        con.execute("CREATE SCHEMA IF NOT EXISTS audit")

        con.execute("""
            CREATE TABLE IF NOT EXISTS audit.silver_quality_log (
                run_id VARCHAR,
                dataset_name VARCHAR,
                input_rows BIGINT,
                accepted_rows BIGINT,
                rejected_rows BIGINT,
                processed_at TIMESTAMPTZ
            )
        """)

        total_input = 0
        total_accepted = 0
        total_rejected = 0

        for table, config in CONFIG.items():
            pk = config["pk"]

            # Convert values safely. Invalid values become NULL.
            conversions = [
                f'TRY_CAST(NULLIF(TRIM("{col}"), \'\') AS {dtype}) '
                f'AS "{col}"'
                for col, dtype in config["types"].items()
            ]

            replace = ""
            if conversions:
                replace = "REPLACE (" + ", ".join(conversions) + ")"

            con.execute(f"""
                CREATE OR REPLACE TEMP TABLE typed_data AS
                SELECT * {replace},
                       COUNT(*) OVER (PARTITION BY "{pk}") AS _pk_count
                FROM bronze.{table}
            """)

            rules = [
                (f'"{pk}" IS NULL OR TRIM("{pk}") = \'\'',
                 "Missing primary key"),
                ("_pk_count > 1", "Duplicate primary key"),
            ]

            rules.extend(config["rules"])

            for fk, parent, parent_pk in config["refs"]:
                rules.append((
                    f'"{fk}" IS NULL OR NOT EXISTS '
                    f'(SELECT 1 FROM silver.{parent} p '
                    f'WHERE p."{parent_pk}" = t."{fk}")',
                    f"Invalid {fk} reference",
                ))

            # Combine all failed rules into a readable reason.
            reason_sql = ", ".join(
                f"CASE WHEN ({condition}) THEN '{reason}' END"
                for condition, reason in rules
            )

            con.execute(f"""
                CREATE OR REPLACE TEMP TABLE checked_data AS
                SELECT t.*,
                       concat_ws('; ', {reason_sql}) AS _reject_reason
                FROM typed_data t
            """)

            con.execute(f"""
                CREATE OR REPLACE TABLE silver.{table} AS
                SELECT * EXCLUDE (_pk_count, _reject_reason)
                FROM checked_data
                WHERE _reject_reason = ''
            """)

            con.execute(f"""
                CREATE OR REPLACE TABLE quarantine.{table} AS
                SELECT * EXCLUDE (_pk_count)
                FROM checked_data
                WHERE _reject_reason <> ''
            """)

            input_rows = con.execute(
                f"SELECT COUNT(*) FROM bronze.{table}"
            ).fetchone()[0]

            accepted = con.execute(
                f"SELECT COUNT(*) FROM silver.{table}"
            ).fetchone()[0]

            rejected = con.execute(
                f"SELECT COUNT(*) FROM quarantine.{table}"
            ).fetchone()[0]

            if input_rows != accepted + rejected:
                raise RuntimeError(f"Row reconciliation failed: {table}")

            con.execute("""
                INSERT INTO audit.silver_quality_log
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, [run_id, table, input_rows, accepted, rejected])

            total_input += input_rows
            total_accepted += accepted
            total_rejected += rejected

            print(
                f"{table:<20} | Input: {input_rows:>7,} "
                f"| Accepted: {accepted:>7,} "
                f"| Rejected: {rejected:>5,}"
            )

        con.execute("COMMIT")

        print("-" * 75)
        print(f"Total input:    {total_input:,}")
        print(f"Total accepted: {total_accepted:,}")
        print(f"Total rejected: {total_rejected:,}")
        print("Silver transformation completed successfully.")

    except Exception:
        con.execute("ROLLBACK")
        print("Silver transformation failed. Changes rolled back.")
        raise

    finally:
        con.close()


if __name__ == "__main__":
    transform()