import argparse
import sqlite3
from pathlib import Path


FUTURE_MINIMUM_LEASE_PAYMENTS = {
    "2012": 84_715,   # all amounts are in thousands of U.S. dollars
    "2013": 77_893,
    "2014": 76_296,
    "2015": 75_970,
    "2016": 75_970,
    "thereafter": 314_269,
}

# Total minimum lease payments taken directly from the disclosure (in thousands)
TOTAL_MINIMUM_LEASE_PAYMENTS = 705_113


def generate_database(db_path: Path) -> None:
    """Generate a synthetic sqlite database containing just enough information
    to answer the question about the percentage of 2016 payments relative to
    total future minimum lease payments under the capital lease obligation.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Detailed schedule of future minimum lease payments (per year / bucket)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payments (
            year TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # 2) Summary information about the capital lease obligation
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_summary (
            metric TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # Populate lease_payments table
    cur.executemany(
        "INSERT OR REPLACE INTO lease_payments (year, amount_thousands) VALUES (?, ?)",
        [(yr, amt) for yr, amt in FUTURE_MINIMUM_LEASE_PAYMENTS.items()],
    )

    # Populate lease_summary table
    cur.execute(
        "INSERT OR REPLACE INTO lease_summary (metric, amount_thousands) VALUES (?, ?)",
        ("total_minimum_lease_payments", TOTAL_MINIMUM_LEASE_PAYMENTS),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directories exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    generate_database(db_path)


if __name__ == "__main__":
    main()
