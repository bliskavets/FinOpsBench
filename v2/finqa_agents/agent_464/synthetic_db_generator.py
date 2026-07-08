import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator (STEP 2)
# ---------------------------------------------------------------------------
# The goal of this generator is to create just enough structured data to allow
# answering the question:
#   "what is the total amount of principle payment paid from 2008 to 2011?"
#
# According to the scenario, quarterly principal payments are scheduled as
# follows (amounts in USD millions):
#   • $5 million – starting with the quarter ending Aug-31-2008
#   • $10 million – starting with the quarter ending Aug-31-2010
#   • $15 million – starting with the quarter ending Aug-31-2011
#
# Because the question only needs the distinct payment amounts that first take
# effect in the period 2008-2011, we materialise those three facts in a small
# SQLite database.  The rest of the reasoning will be done via higher-level
# tools built on top of this database.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_principal_terms (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            effective_year  INTEGER NOT NULL,   -- year when the new level starts
            amount_million  INTEGER NOT NULL    -- principal payment per quarter, in millions USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the principal payment levels relevant to 2008-2011."""
    data = [
        (2008, 5),   # $5 million per quarter starting 2008
        (2010, 10),  # rises to $10 million starting 2010
        (2011, 15),  # rises to $15 million starting 2011
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO loan_principal_terms (effective_year, amount_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for principal-payment task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()