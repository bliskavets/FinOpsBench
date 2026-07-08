import argparse
import sqlite3
from pathlib import Path

# Data mirroring the scenario table (simplified – only what is necessary to answer the question)
REPORTING_UNIT_ROWS = [
    ("north america regional consumer banking", 170, 2518),
    ("emea regional consumer banking", 168, 338),
    ("asia regional consumer banking", 344, 6045),
    ("latin america regional consumer banking", 230, 1800),
    ("securities and banking", 223, 9259),
    ("transaction services", 1716, 1567),
    ("brokerage and asset management", 151, 65),
    ("local consumer lending 2014cards", 121, 4560),
]


def create_database(output_path: Path):
    """Create a SQLite database containing the synthetic finance information.

    The minimal schema required to solve the current task includes a single table:
        reporting_units(id INTEGER PRIMARY KEY, name TEXT, fair_value_percent INTEGER, goodwill_millions INTEGER)
    """
    # Ensure the directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re-)create the database file
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE reporting_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            fair_value_percent INTEGER NOT NULL,
            goodwill_millions INTEGER NOT NULL
        );
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO reporting_units (name, fair_value_percent, goodwill_millions) VALUES (?, ?, ?);",
        REPORTING_UNIT_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    output_path = Path(args.output).expanduser().resolve()
    create_database(output_path)


if __name__ == "__main__":
    main()
