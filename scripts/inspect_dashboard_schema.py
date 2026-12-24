"""Inspect StayWise analytics tables for Streamlit."""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATABASE_PATH = (
    PROJECT_ROOT / "data" / "warehouse" / "staywise.duckdb"
)


def main():
    with duckdb.connect(
        str(DATABASE_PATH),
        read_only=True
    ) as conn:

        tables = conn.execute(
            """
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema IN ('gold', 'dbt')
            ORDER BY table_schema, table_name
            """
        ).fetchall()

        for schema, table in tables:
            print("\n" + "=" * 70)
            print(f"TABLE: {schema}.{table}")
            print("=" * 70)

            columns = conn.execute(
                """
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = ?
                  AND table_name = ?
                ORDER BY ordinal_position
                """,
                [schema, table]
            ).fetchall()

            for name, data_type in columns:
                print(f"{name:<35} {data_type}")


if __name__ == "__main__":
    main()