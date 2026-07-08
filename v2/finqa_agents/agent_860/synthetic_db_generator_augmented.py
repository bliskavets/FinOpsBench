import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
#  Synthetic DB – Augmented version                                               
# -----------------------------------------------------------------------------
# This generator creates a richer schema than the original minimal database.
# We add a companies dimension as well as additional (distractor) rows for
# other companies and years that are NOT relevant for answering the target
# question, thereby lengthening the reasoning path an agent needs to follow.
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create the augmented database schema."""
    cur = conn.cursor()

    # Dimension: companies
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY,
            symbol       TEXT UNIQUE NOT NULL,
            name         TEXT NOT NULL
        );
        """
    )

    # Fact table: yearly share-repurchase statistics per company
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            company_id               INTEGER NOT NULL,
            year                     INTEGER NOT NULL,
            total_cost_usd_millions  REAL,
            total_shares_thousand    REAL,
            avg_price_per_share      REAL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # Some extra tables that are irrelevant to the target query (distraction)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_dividends (
            company_id INTEGER,
            year       INTEGER,
            quarter    INTEGER,
            dividend_per_share REAL,
            PRIMARY KEY (company_id, year, quarter),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert companies and share-repurchase stats (with distractors)."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Companies
    # ------------------------------------------------------------------
    companies = [
        (1, "SLB", "Schlumberger Limited"),
        (2, "AAPL", "Apple Inc."),
        (3, "MSFT", "Microsoft Corporation"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO companies (company_id, symbol, name) VALUES (?, ?, ?);",
        companies,
    )

    # ------------------------------------------------------------------
    # Share-repurchase statistics
    # (All dollar values are in millions just for synthetic purposes.)
    # ------------------------------------------------------------------

    repurchase_rows = [
        #   company_id  year   total_cost  total_shares_k  avg_price
        # --------------------------------------------------------------
        # Schlumberger — includes extra years to make the environment noisy
        (1, 2006,  1_000, 15000.0, 75.00),
        (1, 2007,  1_355, 16336.1, 82.95),
        (1, 2008,  1_819, 21064.7, 86.35),
        (1, 2009,    500,  7825.0, 63.91),
        (1, 2010,    600,  8500.0, 70.00),

        # Apple (distractor data)
        (2, 2007,    500,   7000.0, 71.30),
        (2, 2008,    750,   8200.0, 91.10),
        (2, 2009,    900,   9500.0, 94.50),
        (2, 2010,    950,   9800.0, 97.00),

        # Microsoft (distractor data)
        (3, 2006,    600,  20000.0, 30.25),
        (3, 2007,    650,  21000.0, 31.00),
        (3, 2008,    700,  22000.0, 31.80),
        (3, 2009,    550,  19000.0, 29.00),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO share_repurchases (
            company_id,
            year,
            total_cost_usd_millions,
            total_shares_thousand,
            avg_price_per_share
        ) VALUES (?, ?, ?, ?, ?);
        """,
        repurchase_rows,
    )

    # We also sprinkle in some dividend rows (not needed for answer)
    dividend_rows = [
        (1, 2009, 1, 0.21), (1, 2009, 2, 0.21), (1, 2009, 3, 0.21), (1, 2009, 4, 0.21),
        (2, 2009, 1, 0.14), (2, 2009, 2, 0.14), (2, 2009, 3, 0.14), (2, 2009, 4, 0.14),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO quarterly_dividends (company_id, year, quarter, dividend_per_share) VALUES (?,?,?,?);",
        dividend_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path for the SQLite DB file.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Fresh start each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()