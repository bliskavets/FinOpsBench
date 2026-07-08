import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic DB generator (augmented version)

The augmented schema purposefully introduces a richer structure and several
potentially distracting records so that reaching the final answer requires an
agent to understand which tables / relationships and rows are truly relevant.

Schema overview:

1. years
   - id INTEGER PRIMARY KEY
   - year INTEGER UNIQUE

2. metric_types
   - id INTEGER PRIMARY KEY
   - name TEXT UNIQUE            (e.g. "additions", "deductions", ...)

3. metrics
   - id INTEGER PRIMARY KEY
   - year_id INTEGER  REFERENCES years(id)
   - metric_type_id INTEGER REFERENCES metric_types(id)
   - amount INTEGER             (stored as *whole* USD amount)

The information needed to answer the target question is stored in the
`metric_type == 'additions'` rows for fiscal years 2007, 2008 and 2009 with the
exact amounts taken from the scenario description (96454, 101321, 103698).
All other rows constitute noise intended to make the environment harder.
"""

# Ground-truth additions that are required to compute the expected answer.
KEY_ADDITIONS = {
    2007: 96454,
    2008: 101321,
    2009: 103698,
}

# Other metric types we inject for increased complexity.
DISTRACTOR_METRIC_TYPES = [
    "deductions",
    "revenues",
    "expenses",
    "capital_expenditures",
]


def build_db(db_path: Path):
    # (Re-)create the sqlite database
    if db_path.exists():
        db_path.unlink()  # start from scratch every time for deterministic output

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE metric_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id        INTEGER NOT NULL,
            metric_type_id INTEGER NOT NULL,
            amount         INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (metric_type_id) REFERENCES metric_types(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables (years, metric_types)
    # ------------------------------------------------------------------
    # We include a wider range of fiscal years to mislead naive agents.
    YEARS_TO_INSERT = list(range(2004, 2013))  # 2004-2012 inclusive

    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in YEARS_TO_INSERT])

    ALL_METRIC_TYPES = ["additions", *DISTRACTOR_METRIC_TYPES]
    cur.executemany(
        "INSERT INTO metric_types(name) VALUES (?)", [(name,) for name in ALL_METRIC_TYPES]
    )

    # Map helper: year -> id  ;  metric_type -> id
    cur.execute("SELECT id, year FROM years")
    year_id_map = {year: _id for _id, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM metric_types")
    metric_type_id_map = {name: _id for _id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate fact table (metrics)
    # ------------------------------------------------------------------
    random.seed(42)  # deterministic randomness

    metric_rows = []
    for year in YEARS_TO_INSERT:
        for metric_name in ALL_METRIC_TYPES:
            if metric_name == "additions" and year in KEY_ADDITIONS:
                amount = KEY_ADDITIONS[year]
            else:
                # Random but plausible figure, avoiding collision with key values
                # to eliminate chance of accidental correct answer via wrong rows.
                amount = random.randint(40000, 160000)
                # Extremely small chance of clash; regenerate if so.
                while amount in KEY_ADDITIONS.values():
                    amount = random.randint(40000, 160000)

            metric_rows.append(
                (
                    year_id_map[year],
                    metric_type_id_map[metric_name],
                    amount,
                )
            )

    cur.executemany(
        "INSERT INTO metrics(year_id, metric_type_id, amount) VALUES (?,?,?)",
        metric_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)


if __name__ == "__main__":
    main()