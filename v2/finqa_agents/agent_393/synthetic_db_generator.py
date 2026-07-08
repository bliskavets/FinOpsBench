import sqlite3, argparse, os, datetime, random

"""
Synthetic database generator (basic version).
Creates a very small SQLite database that only contains the facts required to
calculate the percentage change in net cash outflows from 2009 to 2010.

Schema:
    cash_flow (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year INTEGER NOT NULL,   -- four–digit fiscal year end (e.g. 2010)
        category TEXT NOT NULL,         -- e.g. "net cash used in investing activities"
        amount_thousands INTEGER NOT NULL -- signed integer, units = thousands USD
    )

Only the rows needed for the task are inserted (plus a couple of distractors).
The numbers correspond exactly to the values that appear in the original table.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core rows needed for the answer
    core_rows = [
        (2010, "net cash used in investing activities", -95329),
        (2009, "net cash used in investing activities", -49528),
    ]

    # A handful of extra rows (distractors) so that models cannot just fetch the
    # very first match.
    distractor_rows = [
        (2010, "net cash provided by operating activities", 222962),
        (2009, "net cash provided by operating activities", 218805),
        (2010, "net cash used in financing activities", -38597),
        (2009, "net cash used in financing activities", -30160),
        (2008, "net cash used in investing activities", -94959),
    ]

    cur.executemany(
        "INSERT INTO cash_flow (fiscal_year, category, amount_thousands) VALUES (?, ?, ?);",
        core_rows + distractor_rows,
    )
    conn.commit()


def main(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be stored.",
    )
    args = parser.parse_args()

    main(args.output)