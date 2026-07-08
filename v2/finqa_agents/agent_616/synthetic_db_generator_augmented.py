import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a more elaborate SQLite database that stores operating-lease
    commitments in a multi-table, category-level structure together with
    several distracting financial tables.  This schema is intentionally more
    complex than the minimal version so that an agent has to navigate a
    multi-hop reasoning chain to recover the same information.
    """

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------
    # Drop old objects (for idempotent regeneration)
    # ---------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS operating_lease_commitments_detail;
        DROP TABLE IF EXISTS operating_lease_commitment_summary;
        DROP TABLE IF EXISTS lease_categories;
        -- Irrelevant / noise tables
        DROP TABLE IF EXISTS debt_securities;
        DROP TABLE IF EXISTS note_redemptions;
        """
    )

    # ---------------------------------------------
    # Core tables required for answering the question
    # ---------------------------------------------
    cur.execute(
        """
        CREATE TABLE lease_categories (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE operating_lease_commitments_detail (
            year TEXT,
            category_id INTEGER,
            amount REAL,                 -- in millions
            FOREIGN KEY(category_id) REFERENCES lease_categories(category_id)
        )
        """
    )

    # A one-row summary table so an agent could either aggregate detail rows
    # or read the pre-computed grand total.
    cur.execute(
        """
        CREATE TABLE operating_lease_commitment_summary (
            summary_id TEXT PRIMARY KEY,
            total_amount REAL            -- in millions
        )
        """
    )

    # ---------------------------------------------
    # Populate category reference data
    # ---------------------------------------------
    categories = [
        (1, "Office"),
        (2, "Equipment"),
        (3, "Vehicles"),
    ]
    cur.executemany("INSERT INTO lease_categories VALUES (?, ?)", categories)

    # ---------------------------------------------
    # Populate detailed commitment breakdown by year & category
    # The numbers are chosen so that the yearly totals and grand total are
    # identical to the ones in the original (simpler) dataset.
    # ---------------------------------------------
    details = [
        # 2017  -->  95 + 30 + 17 = 142
        ("2017", 1, 95.0),
        ("2017", 2, 30.0),
        ("2017", 3, 17.0),

        # 2018  -->  90 + 25 + 20 = 135
        ("2018", 1, 90.0),
        ("2018", 2, 25.0),
        ("2018", 3, 20.0),

        # 2019  -->  85 + 20 + 20 = 125
        ("2019", 1, 85.0),
        ("2019", 2, 20.0),
        ("2019", 3, 20.0),

        # 2020  -->  80 + 20 + 20 = 120
        ("2020", 1, 80.0),
        ("2020", 2, 20.0),
        ("2020", 3, 20.0),

        # 2021  -->  75 + 17 + 20 = 112
        ("2021", 1, 75.0),
        ("2021", 2, 17.0),
        ("2021", 3, 20.0),

        # Thereafter  -->  180 + 100 + 124 = 404
        ("thereafter", 1, 180.0),
        ("thereafter", 2, 100.0),
        ("thereafter", 3, 124.0),
    ]
    cur.executemany(
        "INSERT INTO operating_lease_commitments_detail (year, category_id, amount) VALUES (?, ?, ?)",
        details,
    )

    # ---------------------------------------------
    # Populate summary table
    # ---------------------------------------------
    cur.execute(
        "INSERT INTO operating_lease_commitment_summary (summary_id, total_amount) VALUES (?, ?)",
        ("overall", 1038.0),
    )

    # ---------------------------------------------
    # Additional distraction tables unrelated to the queried answer
    # ---------------------------------------------
    cur.execute(
        """
        CREATE TABLE debt_securities (
            security_id INTEGER PRIMARY KEY,
            description TEXT,
            coupon REAL,
            maturity_year INTEGER,
            outstanding_amount REAL
        )
        """
    )

    debt_rows = [
        (1, "4.25% notes", 4.25, 2021, 750.0),
        (2, "Floating rate notes", None, 2013, 750.0),
        (3, "2.25% notes", 2.25, 2012, 500.0),
        (4, "3.50% notes", 3.50, 2014, 1000.0),
        (5, "5.0% notes", 5.00, 2019, 1000.0),
        (6, "6.25% notes", 6.25, 2017, 700.0),
    ]
    cur.executemany(
        "INSERT INTO debt_securities (security_id, description, coupon, maturity_year, outstanding_amount) VALUES (?, ?, ?, ?, ?)",
        debt_rows,
    )

    cur.execute(
        """
        CREATE TABLE note_redemptions (
            redemption_id INTEGER PRIMARY KEY,
            security_id INTEGER,
            redemption_date TEXT,
            redemption_price REAL,
            FOREIGN KEY(security_id) REFERENCES debt_securities(security_id)
        )
        """
    )

    # Commit all changes and close connection
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic financial database (hard mode)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.  Default: synthetic_finance.db",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
