import argparse
import sqlite3
from pathlib import Path

# Values taken from the scenario table (already cleaned from $ / commas)
PAYMENTS_DATA = [
    ("2017", 176138),
    ("2018", 166961),
    ("2019", 142987),
    ("2020", 124856),
    ("2021", 118168),
    ("2022 and thereafter", 626495),
    ("total future minimum sponsorship and other payments", 1355605)
]

def create_database(db_path: Path):
    """Creates a SQLite database and populates it with sponsorship payment data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure a clean slate if the generator is executed several times.
    cur.execute("DROP TABLE IF EXISTS sponsorship_minimum_payments")

    cur.execute(
        """
        CREATE TABLE sponsorship_minimum_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label TEXT NOT NULL,
            amount INTEGER NOT NULL  -- stored as integer value representing USD in thousands
        );
        """
    )

    cur.executemany(
        "INSERT INTO sponsorship_minimum_payments (period_label, amount) VALUES (?, ?);",
        PAYMENTS_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database with sponsorship payment obligations.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    output_path = Path(args.output).expanduser().resolve()
    create_database(output_path)


if __name__ == "__main__":
    main()
