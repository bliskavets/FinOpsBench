import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a minimal SQLite database that stores accumulated other comprehensive
    earnings (loss) figures needed to answer the question.
    Only the data points that are ultimately useful are inserted, but the
    structure allows future augmentation.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove existing db if exists (to allow re-generation)
    if Path(db_path).exists():
        Path(db_path).unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE comprehensive_earnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_label TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value REAL NOT NULL  -- accumulated other comprehensive earnings (loss)
        );
        """
    )

    # Insert synthetic rows (values are pulled from the scenario’s table)
    rows = [
        ("december 31 2004", 2004, 33.2),
        ("december 31 2005", 2005, -100.7),
        ("december 31 2006", 2006, -29.5),
        ("december 31 2007", 2007, 106.9),
    ]
    cur.executemany(
        "INSERT INTO comprehensive_earnings (date_label, fiscal_year, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for comprehensive earnings question")
    parser.add_argument("--output", type=str, default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()