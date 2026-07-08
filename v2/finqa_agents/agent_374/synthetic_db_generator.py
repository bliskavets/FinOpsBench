import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
Creates a minimal SQLite database that contains only the pieces of information
needed to compute the growth rate in cash dividends received in 2010 compared to
2009.

Schema (v1):
    dividends
        year            INTEGER PRIMARY KEY
        amount_million  REAL    -- dividend amount expressed in US$ millions

The data inserted correspond to the narrative in the scenario:
    2009  -> 56  (million USD)
    2010  -> 71  (million USD)
    2011  -> 78  (million USD)  -- included for completeness even though not
                                  necessary for the asked question.
"""

# ---------------------------------------------------------------------------
# Helper / core logic
# ---------------------------------------------------------------------------

def create_dividends_table(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            year            INTEGER PRIMARY KEY,
            amount_million  REAL NOT NULL
        )
        """
    )


def seed_dividends(conn: sqlite3.Connection):
    data = [
        (2009, 56.0),
        (2010, 71.0),
        (2011, 78.0),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO dividends (year, amount_million) VALUES (?, ?)",
        data,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_dividends_table(conn)
        seed_dividends(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be generated",
    )
    args = parser.parse_args()

    main(args.output)
