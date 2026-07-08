import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Database Generator (baseline version)
# ---------------------------------------------------------------------------
# This script creates a tiny SQLite database that contains exactly the data
# needed to answer the question:
# "what is the total combined experience loss aon , ( in millions ) ?"
#
# Schema
# ======
# Table: combined_experience_loss
#     id          INTEGER PRIMARY KEY AUTOINCREMENT
#     country      TEXT                -- country / region name
#     loss_million INTEGER             -- loss amount in millions of USD
# ---------------------------------------------------------------------------

DATA = [
    ("u.k.", 2012),
    ("u.s.", 1219),
    ("other", 402),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS combined_experience_loss (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL,
            loss_million INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO combined_experience_loss (country, loss_million) VALUES (?, ?);",
        DATA,
    )
    conn.commit()


def generate_database(db_path: Path):
    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # Create and populate DB
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for baseline environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
