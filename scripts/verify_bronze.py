"""Verify StayWise Bronze tables and ingestion metadata."""

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse" / "staywise.duckdb"

EXPECTED_COUNTS = {
    "guests": 10000,
    "hosts": 1000,
    "properties": 2000,
    "bookings": 50000,
    "payments": 50000,
    "reviews": 20000,
    "support_tickets": 15000,
}


def main():
    conn = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        print("BRONZE ROW COUNT VERIFICATION")
        print("-" * 65)

        total = 0
        passed = True

        for table, expected in EXPECTED_COUNTS.items():
            actual = conn.execute(
                f"SELECT COUNT(*) FROM bronze.{table}"
            ).fetchone()[0]

            status = "PASS" if actual == expected else "FAIL"

            if actual != expected:
                passed = False

            total += actual

            print(
                f"{table:20} | {actual:>7,} | "
                f"Expected: {expected:>7,} | {status}"
            )

        print("-" * 65)
        print(f"Total Bronze rows: {total:,}")

        print("\nAVAILABLE SCHEMAS")
        schemas = conn.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN ('bronze', 'silver', 'gold', 'audit')
            ORDER BY schema_name
        """).fetchall()

        for schema in schemas:
            print(schema[0])

        print("\nLATEST INGESTION BATCH")
        latest_batch = conn.execute("""
            SELECT batch_id
            FROM audit.ingestion_log
            ORDER BY ingested_at DESC
            LIMIT 1
        """).fetchone()[0]

        logs = conn.execute("""
            SELECT dataset_name, row_count
            FROM audit.ingestion_log
            WHERE batch_id = ?
            ORDER BY dataset_name
        """, [latest_batch]).fetchall()

        for dataset, count in logs:
            print(f"{dataset:20} | {count:>7,}")

        print("\nSAMPLE BRONZE BOOKINGS")
        sample = conn.execute("""
            SELECT
                booking_id,
                guest_id,
                property_id,
                booking_status,
                total_amount,
                _source_file,
                _ingested_at
            FROM bronze.bookings
            LIMIT 5
        """).fetchdf()

        print(sample.to_string(index=False))

        if not passed:
            raise SystemExit("Bronze verification failed.")

        print("\nAll Bronze row count checks passed.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()