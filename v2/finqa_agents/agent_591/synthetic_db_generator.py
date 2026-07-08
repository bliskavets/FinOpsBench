import argparse
import sqlite3
from pathlib import Path


PROJECT_ROWS = [
    # project_name, location, fuel, gross_mw, acquisition_year
    ("ballylumford", "united kingdom", "gas", 1246, 2010),
    ("jhrh (1)", "china", "hydro", 379, 2010),
    ("nueva ventanas", "chile", "coal", 272, 2010),
    ("st . nikola", "bulgaria", "wind", 156, 2010),
    ("guacolda 4 (2)", "chile", "coal", 152, 2010),
    ("dong qi (3)", "china", "wind", 49, 2010),
    ("huanghua ii (3)", "china", "wind", 49, 2010),
    ("st . patrick", "france", "wind", 35, 2010),
    ("north rhins", "scotland", "wind", 22, 2010),
    ("kepezkaya", "turkey", "hydro", 28, 2010),
    ("damlapinar (4)", "turkey", "hydro", 16, 2010),
]


def create_db(db_path: Path):
    """Create sqlite database with a single table containing project information."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if exists for idempotency in local experiments
    cur.execute("DROP TABLE IF EXISTS projects")

    cur.execute(
        """
        CREATE TABLE projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            location TEXT NOT NULL,
            fuel TEXT NOT NULL,
            gross_mw INTEGER NOT NULL,
            acquisition_year INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO projects (project_name, location, fuel, gross_mw, acquisition_year) VALUES (?, ?, ?, ?, ?)",
        PROJECT_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite DB to create")
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
