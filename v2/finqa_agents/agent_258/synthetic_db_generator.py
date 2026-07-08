import argparse
import os
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create a minimal SQLite database containing Morgan Stanley 2012 equity changes.

    The schema purposefully captures only the pieces of information that are
    required to compute "total cash returned to shareholders", i.e. cash
    dividends and share repurchases.  Additional rows are added for realism,
    but they are not necessary for answering the question.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove existing database so that repeated calls produce a fresh copy
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table is enough for the basic environment
    cur.execute(
        """
        CREATE TABLE equity_changes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            change_type TEXT    NOT NULL,   -- e.g. 'dividends', 'share_repurchases'
            amount      REAL    NOT NULL    -- negative for cash outflow, positive for inflow
        );
        """
    )

    # Data specifically required for the 2012 calculation
    rows = [
        (2012, "dividends", -497.0),            # Cash outflow for dividends
        (2012, "share_repurchases", -227.0),    # Cash outflow for buy-backs
        # Some additional 2012 changes (noise)
        (2012, "net_income", 68.0),
        (2012, "other_comprehensive_income", -516.0),
        # A couple of 2011 numbers (more noise)
        (2011, "dividends", -450.0),
        (2011, "share_repurchases", -300.0),
    ]
    cur.executemany(
        "INSERT INTO equity_changes (year, change_type, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")