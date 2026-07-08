import argparse
import sqlite3

"""
This script generates a minimal synthetic SQLite database that contains
just enough information to allow downstream tools to compute the fair value
(per-share price) of Hologic common stock issued in the AEG acquisition.

The database purposely mirrors a very small slice of the real scenario so
that later tools can illustrate multi-hop reasoning.  Only the figures that
are absolutely required – the total equity value attributed to the issued
shares and the count of shares issued – are stored.

Table created
-------------
acquisition_equity_details
    id                  INTEGER PRIMARY KEY
    acquisition_name    TEXT        -- Friendly identifier of the deal
    shares_issued       INTEGER     -- Number of shares issued in the deal
    equity_value_usd_k  REAL        -- Aggregate fair value of those shares (in thousands USD)
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the generator idempotent
    cur.execute("DROP TABLE IF EXISTS acquisition_equity_details;")

    cur.execute(
        """
        CREATE TABLE acquisition_equity_details (
            id INTEGER PRIMARY KEY,
            acquisition_name TEXT NOT NULL,
            shares_issued INTEGER NOT NULL,
            equity_value_usd_k REAL NOT NULL
        );
        """
    )

    # Insert the single row we need for the question.
    # 110 shares valued at 5,300 (in thousands USD) => 48.2 per share when rounded to 1 dec.
    cur.execute(
        """
        INSERT INTO acquisition_equity_details (acquisition_name, shares_issued, equity_value_usd_k)
        VALUES (?, ?, ?);
        """,
        (
            "AEG Acquisition – Hologic common stock issuance",
            110,
            5300.0,
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the AEG acquisition task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
