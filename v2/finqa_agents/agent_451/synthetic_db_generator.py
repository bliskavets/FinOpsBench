import argparse
import sqlite3

"""
Corrected synthetic database generator for the Asset-Retirement-Obligation (ARO) task.

The agent eventually needs to calculate the percentage increase in ARO from
2006 to 2007.  Practically that only requires two figures that are both
reported inside the 2007 row of the table disclosed in the scenario:

* Beginning ARO balance for 2007  →  1 044 (this equals the ending balance of 2006)
* Ending   ARO balance for 2007  →  1 134

Storing **one row (year = 2007)** therefore suffices.  We eliminate the earlier
attempt to insert a 2006 row that had a NULL beginning balance – that NULL
conflicted with the NOT-NULL column constraint and triggered an
`IntegrityError` during DB creation.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the single table needed for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aro_balances (
            year INTEGER PRIMARY KEY,
            beginning_balance_mil REAL NOT NULL,
            ending_balance_mil    REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the 2007 opening and closing ARO balances (figures in millions USD)."""
    cur = conn.cursor()

    # 2007 balances extracted from the disclosure
    year = 2007
    beginning_balance_mil = 1044.0  # equals 2006 ending balance
    ending_balance_mil = 1134.0

    cur.execute(
        """
        INSERT OR REPLACE INTO aro_balances (year, beginning_balance_mil, ending_balance_mil)
        VALUES (?,?,?);
        """,
        (year, beginning_balance_mil, ending_balance_mil),
    )
    conn.commit()


def main(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the ARO task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite database file to create",
    )
    args = parser.parse_args()

    main(args.output)