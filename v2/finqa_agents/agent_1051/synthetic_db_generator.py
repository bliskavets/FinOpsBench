import argparse
import os
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB Generator for Financial Scenario
# ---------------------------------------------------------------------------
# This script generates a lightweight SQLite database that contains exactly
# the information required to answer the ROI question for UPS as well as the
# comparison indices that were present in the original disclosure.  The goal
# of this *initial* generator is to keep the schema reasonably simple so that
# the basic-plan code can interact with it through high-level tools in the
# next steps.  A more elaborate version will be produced later.
# ---------------------------------------------------------------------------

UPS_PRICES = {
    "12/31/04": 100.00,
    "12/31/05": 89.49,
    "12/31/06": 91.06,
    "12/31/07": 87.88,
    "12/31/08": 70.48,
    "12/31/09": 75.95,
}

SP500_PRICES = {
    "12/31/04": 100.00,
    "12/31/05": 104.91,
    "12/31/06": 121.48,
    "12/31/07": 128.15,
    "12/31/08": 80.74,
    "12/31/09": 102.11,
}

DJTA_PRICES = {
    "12/31/04": 100.00,
    "12/31/05": 111.65,
    "12/31/06": 122.61,
    "12/31/07": 124.35,
    "12/31/08": 97.72,
    "12/31/09": 115.88,
}

COMPANY_PRICE_MAP = {
    "United Parcel Service Inc.": UPS_PRICES,
    "S&P 500 Index": SP500_PRICES,
    "Dow Jones Transportation Average": DJTA_PRICES,
}


def build_db(path: str):
    # Delete old file for idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Schema -----------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE prices (
            company_id INTEGER NOT NULL,
            as_of_date TEXT NOT NULL,
            price      REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            UNIQUE(company_id, as_of_date)
        );
        """
    )

    # Populate ----------------------------------------------------------------
    for company_name, price_map in COMPANY_PRICE_MAP.items():
        # Insert company
        cur.execute("INSERT INTO companies(name) VALUES (?)", (company_name,))
        company_id = cur.lastrowid

        # Insert prices
        for date_str, price in price_map.items():
            cur.execute(
                "INSERT INTO prices(company_id, as_of_date, price) VALUES (?,?,?)",
                (company_id, date_str, price),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic financial SQLite database for testing agents."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where SQLite database should be written.",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
