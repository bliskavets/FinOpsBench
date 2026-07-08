import argparse
import sqlite3

# ----------------------------------------------------------------------------
# Synthetic database generator for the financial scenario.
# ----------------------------------------------------------------------------
# The goal is to persist in a local SQLite database the minimum amount of
# information required to answer the question:
#     "what is the percentage of unconsolidated units among the total units?"
#
# We model the relevant excerpt of the disclosure with a single table that
# stores unit counts by ownership category (consolidated, unconsolidated,
# total).  This keeps the schema minimal for the initial, non-augmented stage.
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the tables required for the scenario."""
    cur = conn.cursor()

    # A simple table containing, for each ownership category, the number of
    # communities and the associated apartment units.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS multifamily_units (
            category TEXT PRIMARY KEY,
            communities INTEGER NOT NULL,
            units INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the rows necessary for solving the task."""
    rows = [
        ("consolidated", 303, 100_595),
        ("unconsolidated", 1, 269),
        ("total", 304, 100_864),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO multifamily_units(category, communities, units) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main(output_path: str):
    # Connect to (or create) the SQLite database file.
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
