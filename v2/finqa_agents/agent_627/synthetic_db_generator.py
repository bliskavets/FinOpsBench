import argparse
import sqlite3
import os
from pathlib import Path

PROJECT_DATA = [
    # project_name, location, fuel, gross_mw, aes_equity_interest_pct (numeric)
    ("ballylumford", "united kingdom", "gas", 1246, 100),
    ("jhrh (1)", "china", "hydro", 379, 35),
    ("nueva ventanas", "chile", "coal", 272, 71),
    ("st . nikola", "bulgaria", "wind", 156, 89),
    ("guacolda 4 (2)", "chile", "coal", 152, 35),
    ("dong qi (3)", "china", "wind", 49, 49),
    ("huanghua ii (3)", "china", "wind", 49, 49),
    ("st . patrick", "france", "wind", 35, 100),
    ("north rhins", "scotland", "wind", 22, 100),
    ("kepezkaya", "turkey", "hydro", 28, 51),
    ("damlapinar (4)", "turkey", "hydro", 16, 51),
]


def create_database(db_path: str):
    """Create SQLite database file at db_path and populate it with synthetic data."""
    # Ensure parent directory exists
    Path(os.path.dirname(db_path)).mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if exists (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS projects2010")

    # Create table
    cur.execute(
        """
        CREATE TABLE projects2010 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            location TEXT NOT NULL,
            fuel TEXT NOT NULL,
            gross_mw INTEGER NOT NULL,
            aes_equity_interest_pct REAL NOT NULL
        )
        """
    )

    # Insert data
    cur.executemany(
        """
        INSERT INTO projects2010 (project_name, location, fuel, gross_mw, aes_equity_interest_pct)
        VALUES (?, ?, ?, ?, ?)
        """,
        PROJECT_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the 2010 project portfolio question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB should be written.")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
