"""Verify StayWise Gold analytics against Silver data."""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse" / "staywise.duckdb"


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    checks = []

    def scalar(sql):
        return con.execute(sql).fetchone()[0]

    def check(name, actual, expected):
        passed = actual == expected
        checks.append(passed)
        status = "PASS" if passed else "FAIL"
        print(f"{name:<38} | {status} "
              f"| Actual: {actual} | Expected: {expected}")

    try:
        print("STAYWISE GOLD VERIFICATION")
        print("-" * 75)

        check("Executive KPI rows",
              scalar("SELECT COUNT(*) FROM gold.executive_kpis"), 1)

        check("Total bookings",
              scalar("SELECT total_bookings FROM gold.executive_kpis"),
              scalar("SELECT COUNT(*) FROM silver.bookings"))

        check("Booking status reconciliation",
              scalar("""
                  SELECT completed_bookings + confirmed_bookings
                         + cancelled_bookings
                  FROM gold.executive_kpis
              """),
              scalar("SELECT COUNT(*) FROM silver.bookings"))

        check("City booking reconciliation",
              scalar("SELECT SUM(total_bookings) FROM gold.city_performance"),
              scalar("SELECT COUNT(*) FROM silver.bookings"))

        check("Monthly booking reconciliation",
              scalar("""
                  SELECT SUM(total_bookings)
                  FROM gold.monthly_booking_trends
              """),
              scalar("SELECT COUNT(*) FROM silver.bookings"))

        check("Property coverage",
              scalar("SELECT COUNT(*) FROM gold.property_performance"),
              scalar("SELECT COUNT(*) FROM silver.properties"))

        check("Guest coverage",
              scalar("SELECT COUNT(*) FROM gold.guest_activity"),
              scalar("SELECT COUNT(*) FROM silver.guests"))

        check("Payment transaction reconciliation",
              scalar("""
                  SELECT SUM(total_transactions)
                  FROM gold.payment_performance
              """),
              scalar("SELECT COUNT(*) FROM silver.payments"))

        check("Support ticket reconciliation",
              scalar("""
                  SELECT SUM(total_tickets)
                  FROM gold.support_issue_analytics
              """),
              scalar("SELECT COUNT(*) FROM silver.support_tickets"))

        check("Completed booking value",
              scalar("""
                  SELECT completed_booking_value
                  FROM gold.executive_kpis
              """),
              scalar("""
                  SELECT COALESCE(SUM(total_amount), 0)
                  FROM silver.bookings
                  WHERE booking_status = 'Completed'
              """))

        check("City booking value reconciliation",
              scalar("""
                  SELECT SUM(completed_booking_value)
                  FROM gold.city_performance
              """),
              scalar("""
                  SELECT completed_booking_value
                  FROM gold.executive_kpis
              """))

        print("-" * 75)
        failed = checks.count(False)
        print(f"Total checks: {len(checks)}")
        print(f"Passed:       {checks.count(True)}")
        print(f"Failed:       {failed}")

        if failed:
            print("Gold verification FAILED.")
            raise SystemExit(1)

        print("All Gold verification checks passed.")

    finally:
        con.close()


if __name__ == "__main__":
    main()