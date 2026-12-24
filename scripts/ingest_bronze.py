"""Load StayWise raw CSV files into DuckDB Bronze tables."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "warehouse" / "staywise.duckdb"

DATASETS = [
    "guests",
    "hosts",
    "properties",
    "bookings",
    "payments",
    "reviews",
    "support_tickets",
]


def initialize_warehouse(conn):
    conn.execute("CREATE SCHEMA IF NOT EXISTS bronze")
    conn.execute("CREATE SCHEMA IF NOT EXISTS silver")
    conn.execute("CREATE SCHEMA IF NOT EXISTS gold")
    conn.execute("CREATE SCHEMA IF NOT EXISTS audit")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit.ingestion_log (
            batch_id VARCHAR,
            dataset_name VARCHAR,
            source_file VARCHAR,
            row_count BIGINT,
            ingested_at TIMESTAMPTZ
        )
    """)


def ingest_dataset(conn, dataset, batch_id, ingested_at):
    file_path = RAW_DIR / f"{dataset}.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Missing source file: {file_path}")

    conn.execute(
        f"""
        CREATE OR REPLACE TABLE bronze.{dataset} AS
        SELECT
            *,
            ?::VARCHAR AS _source_file,
            ?::VARCHAR AS _batch_id,
            ?::TIMESTAMPTZ AS _ingested_at
        FROM read_csv(
            ?,
            header = true,
            all_varchar = true
        )
        """,
        [
            file_path.name,
            batch_id,
            ingested_at,
            str(file_path),
        ],
    )

    row_count = conn.execute(
        f"SELECT COUNT(*) FROM bronze.{dataset}"
    ).fetchone()[0]

    conn.execute(
        """
        INSERT INTO audit.ingestion_log
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            batch_id,
            dataset,
            file_path.name,
            row_count,
            ingested_at,
        ],
    )

    print(f"{dataset:20} | {row_count:>7,} rows | SUCCESS")
    return row_count


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    batch_id = str(uuid4())
    ingested_at = datetime.now(timezone.utc)

    print("StayWise Bronze ingestion started")
    print(f"Batch ID: {batch_id}")
    print("-" * 65)

    conn = duckdb.connect(str(DB_PATH))

    try:
        conn.execute("BEGIN TRANSACTION")
        initialize_warehouse(conn)

        total_rows = 0

        for dataset in DATASETS:
            total_rows += ingest_dataset(
                conn, dataset, batch_id, ingested_at
            )

        conn.execute("COMMIT")

        print("-" * 65)
        print(f"Total rows ingested: {total_rows:,}")
        print(f"Warehouse: {DB_PATH}")
        print("Bronze ingestion completed successfully.")

    except Exception:
        conn.execute("ROLLBACK")
        print("Bronze ingestion failed. Changes rolled back.")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()