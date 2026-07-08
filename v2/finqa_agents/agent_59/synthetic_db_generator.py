import argparse
import sqlite3
from pathlib import Path

# Data derived from the scenario description
ROWS = [
    ("2017", 176_138),
    ("2018", 166_961),
    ("2019", 142_987),
    ("2020", 124_856),
    ("2021", 118_168),
    ("2022 and thereafter", 626_495),
    ("total future minimum sponsorship and other payments", 1_355_605),
]

def create_db(db_path: str):
    """Creates the sqlite database with the sponsorship schedule table and populates it."""
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (for idempotency during testing)
    cur.execute("DROP TABLE IF EXISTS sponsorship_schedule;")

    # Create table
    cur.execute(
        """
        CREATE TABLE sponsorship_schedule (
            year_label TEXT PRIMARY KEY,
            amount INTEGER NOT NULL
        );
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO sponsorship_schedule (year_label, amount) VALUES (?, ?);",
        ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for sponsorship schedule.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
