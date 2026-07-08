import argparse
import sqlite3
from pathlib import Path

# Values extracted from the scenario (in millions)
EQUITY_DATA = [
    (2012, 2800.0),
    (2013, 3930.0),
    (2014, 3813.0)
]

def create_database(db_path: Path):
    """Create a SQLite database containing a minimal schema that allows the
    question about average equity-securities revenue to be answered.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A single table is enough for the basic environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_securities (
            year INTEGER PRIMARY KEY,
            value_millions REAL
        );
        """
    )

    # Insert the rows needed to answer the question.
    cur.executemany(
        "INSERT OR REPLACE INTO equity_securities (year, value_millions) VALUES (?, ?);",
        EQUITY_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # replace old db if present

    create_database(db_path)


if __name__ == "__main__":
    main()