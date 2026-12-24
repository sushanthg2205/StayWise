"""Verify StayWise Silver tables and data quality."""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse" / "staywise.duckdb"

PRIMARY_KEYS = {
    "guests": "guest_id",
    "hosts": "host_id",
    "properties": "property_id",
    "bookings": "booking_id",
    "payments": "payment_id",
    "reviews": "review_id",
    "support_tickets": "ticket_id",
}

FOREIGN_KEYS = [
    ("properties", "host_id", "hosts", "host_id"),
    ("bookings", "guest_id", "guests", "guest_id"),
    ("bookings", "property_id", "properties", "property_id"),
    ("payments", "booking_id", "bookings", "booking_id"),
    ("reviews", "booking_id", "bookings", "booking_id"),
    ("reviews", "guest_id", "guests", "guest_id"),
    ("reviews", "property_id", "properties", "property_id"),
    ("support_tickets", "booking_id", "bookings", "booking_id"),
    ("support_tickets", "guest_id", "guests", "guest_id"),
]


def count(con, query):
    return con.execute(query).fetchone()[0]


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    failures = 0
    total_bronze = 0
    total_silver = 0
    total_quarantine = 0

    try:
        print("STAYWISE SILVER VERIFICATION")
        print("-" * 75)

        print("\n1. ROW RECONCILIATION")

        for table in PRIMARY_KEYS:
            bronze = count(
                con, f"SELECT COUNT(*) FROM bronze.{table}"
            )
            silver = count(
                con, f"SELECT COUNT(*) FROM silver.{table}"
            )
            quarantine = count(
                con, f"SELECT COUNT(*) FROM quarantine.{table}"
            )

            passed = bronze == silver + quarantine
            status = "PASS" if passed else "FAIL"

            if not passed:
                failures += 1

            total_bronze += bronze
            total_silver += silver
            total_quarantine += quarantine

            print(
                f"{table:<20} | Bronze: {bronze:>7,} "
                f"| Silver: {silver:>7,} "
                f"| Quarantine: {quarantine:>5,} | {status}"
            )

        print("\n2. PRIMARY KEY CHECKS")

        for table, pk in PRIMARY_KEYS.items():
            missing = count(con, f"""
                SELECT COUNT(*)
                FROM silver.{table}
                WHERE {pk} IS NULL OR TRIM({pk}) = ''
            """)

            duplicates = count(con, f"""
                SELECT COUNT(*)
                FROM (
                    SELECT {pk}
                    FROM silver.{table}
                    GROUP BY {pk}
                    HAVING COUNT(*) > 1
                ) d
            """)

            passed = missing == 0 and duplicates == 0
            status = "PASS" if passed else "FAIL"

            if not passed:
                failures += 1

            print(
                f"{table:<20} | Missing: {missing} "
                f"| Duplicate keys: {duplicates} | {status}"
            )

        print("\n3. FOREIGN KEY CHECKS")

        for child, fk, parent, pk in FOREIGN_KEYS:
            orphans = count(con, f"""
                SELECT COUNT(*)
                FROM silver.{child} c
                WHERE c.{fk} IS NULL
                   OR NOT EXISTS (
                       SELECT 1
                       FROM silver.{parent} p
                       WHERE p.{pk} = c.{fk}
                   )
            """)

            status = "PASS" if orphans == 0 else "FAIL"

            if orphans:
                failures += 1

            print(
                f"{child}.{fk} -> {parent}.{pk} "
                f"| Orphans: {orphans} | {status}"
            )

        print("\n4. QUARANTINE REASONS")

        for table in PRIMARY_KEYS:
            reasons = con.execute(f"""
                SELECT _reject_reason, COUNT(*) AS rejected_rows
                FROM quarantine.{table}
                GROUP BY _reject_reason
                ORDER BY rejected_rows DESC
            """).fetchall()

            if not reasons:
                print(f"{table:<20} | No rejected records")
            else:
                for reason, rows in reasons:
                    print(f"{table:<20} | {reason} | {rows:,}")

        print("\n" + "-" * 75)
        print(f"Total Bronze rows:     {total_bronze:,}")
        print(f"Total Silver rows:     {total_silver:,}")
        print(f"Total Quarantine rows: {total_quarantine:,}")

        if total_bronze:
            rate = total_silver / total_bronze * 100
            print(f"Acceptance rate:       {rate:.2f}%")

        print(f"Failed checks:         {failures}")

        if failures:
            print("Silver verification FAILED.")
            raise SystemExit(1)

        print("All Silver verification checks passed.")

    finally:
        con.close()


if __name__ == "__main__":
    main()