import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the
# information required to answer the question:
#     "Was the average exercise price (dollars per barrel) of put options
#      expiring in 2009 greater than that of call options?"
#
# The database schema is intentionally simple for the *basic* environment. A
# single table called `option_contracts` stores option metadata. The *augmented*
# version generated later will expand on this structure.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the tables needed for the basic environment."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS option_contracts (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            option_type         TEXT    NOT NULL,    -- "put" or "call"
            expiration_year     INTEGER NOT NULL,
            average_price       REAL    NOT NULL,    -- dollars per barrel
            volume_per_day      INTEGER NOT NULL     -- barrels per day
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert only the rows required to answer the question."""
    data = [
        ("put",  2009, 50.50, 20000),  # Put options purchased
        ("call", 2009, 90.50, 15000),  # Call options sold
    ]

    conn.executemany(
        """
        INSERT INTO option_contracts (option_type, expiration_year, average_price, volume_per_day)
        VALUES (?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database (basic version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure the output directory exists
    out_path = Path(args.output)
    if out_path.exists():
        out_path.unlink()  # remove existing DB to start cleanly
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Create and populate the DB
    with sqlite3.connect(out_path) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic database created at: {out_path.resolve()}")


if __name__ == "__main__":
    main()
