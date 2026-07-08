import argparse
import sqlite3

"""
Synthetic database generator for the Humana / Metropolitan acquisition scenario.
Creates the minimal schema required to answer the question:
"What are the total current assets of Metropolitan?"

Schema overview
---------------
Table: metropolitan_assets
    id              INTEGER PRIMARY KEY
    asset_name      TEXT            -- e.g. "cash and cash equivalents"
    asset_type      TEXT            -- 'current_asset', 'long_term_asset', 'liability'
    amount_millions REAL            -- numeric amount in millions of USD

Only three rows are strictly necessary to compute the answer, but we also insert
additional rows to resemble the full disclosure (helpful for the later
"augmented" step).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metropolitan_assets (
            id INTEGER PRIMARY KEY,
            asset_name TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic data that mirrors the numbers in the report."""
    assets = [
        # Current assets (needed to answer the question)
        ("cash and cash equivalents", "current_asset", 49),
        ("receivables net", "current_asset", 28),
        ("other current assets", "current_asset", 40),

        # Non-current assets (not needed but included for realism)
        ("property and equipment", "long_term_asset", 22),
        ("goodwill", "long_term_asset", 569),
        ("other intangible assets", "long_term_asset", 263),
        ("other long-term assets", "long_term_asset", 1),

        # Liabilities (negative values are stored here as negatives)
        ("current liabilities", "liability", -22),
        ("other long-term liabilities", "liability", -99),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO metropolitan_assets (asset_name, asset_type, amount_millions)
        VALUES (?, ?, ?)
        """,
        assets,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite DB file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
