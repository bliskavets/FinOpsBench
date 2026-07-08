import argparse
import sqlite3
from pathlib import Path
import random

"""
Step 5 – synthetic_db_generator_augmented.py
-------------------------------------------
This *augmented* version of the database creator introduces a richer schema and
significantly more data than the minimal database produced in Step 2.  The goal
is **not** to change the factual numbers needed for the final answer, but to
make the information more deeply buried and surrounded by distracting (yet
plausible) records so that an agent must reason through several hops.

Schema overview
===============
1. years
   id   INTEGER  PRIMARY-KEY
   year INTEGER  UNIQUE NOT NULL               -- e.g. 2005

2. metric_types
   id      INTEGER  PRIMARY-KEY
   name    TEXT     UNIQUE NOT NULL            -- e.g. "diluted", "basic"
   unit    TEXT                                 -- e.g. "millions"

3. share_metrics
   id             INTEGER  PRIMARY-KEY
   year_id        INTEGER  REFERENCES years(id)
   metric_type_id INTEGER  REFERENCES metric_types(id)
   value          REAL     NOT NULL

   A composite of (year_id, metric_type_id) is UNIQUE.

4. stock_option_activity   (IRRELEVANT FOR THE ANSWER, serves as noise)
   id          INTEGER  PRIMARY-KEY
   year_id     INTEGER  REFERENCES years(id)
   granted     REAL
   exercised   REAL
   expired     REAL

5. treasury_share_repurchases (MORE DISTRACTION)
   id          INTEGER  PRIMARY-KEY
   year_id     INTEGER  REFERENCES years(id)
   shares      REAL      -- in millions
   amount_usd  REAL      -- in millions USD

Only *share_metrics* contains the diluted share counts that matter, and those
values are split out by metric_type.

Data Population
===============
•   True values (from the 10-K snippet) are inserted for 2005-2007.
•   Dummy but realistic-looking values are inserted for 2003-2004 and 2008 to
    enlarge the table and add potential confusion.
•   Irrelevant tables are filled with randomised yet sensible data.

The database is written to the path supplied via `--output` (default:
`synthetic_finance.db`).  If the file already exists it is **overwritten** to
avoid stale data.
"""

TRUE_DILUTED_VALUES = {
    2005: 249.8,
    2006: 245.4,
    2007: 237.5,
}

# For basic & dilutive effect (not strictly required but inserted for realism)
TRUE_BASIC_VALUES = {2005: 247.1, 2006: 243.0, 2007: 235.5}
TRUE_DILUTIVE_EFFECT = {2005: 2.7, 2006: 2.4, 2007: 2.0}

ADDITIONAL_YEARS = [2003, 2004, 2008]  # filler years with randomised numbers


def create_connection(db_path: Path) -> sqlite3.Connection:
    if db_path.exists():
        db_path.unlink()  # start fresh each time
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT  UNIQUE NOT NULL,
            unit TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE share_metrics (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id        INTEGER NOT NULL,
            metric_type_id INTEGER NOT NULL,
            value          REAL    NOT NULL,
            UNIQUE(year_id, metric_type_id),
            FOREIGN KEY(year_id)        REFERENCES years(id),
            FOREIGN KEY(metric_type_id) REFERENCES metric_types(id)
        );
        """
    )

    # Distraction tables ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE stock_option_activity (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id  INTEGER NOT NULL,
            granted  REAL,
            exercised REAL,
            expired   REAL,
            FOREIGN KEY(year_id) REFERENCES years(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE treasury_share_repurchases (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER NOT NULL,
            shares      REAL,   -- in millions
            amount_usd  REAL,   -- in millions USD
            FOREIGN KEY(year_id) REFERENCES years(id)
        );
        """
    )

    conn.commit()


def insert_reference_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert years
    all_years = sorted(set(list(TRUE_DILUTED_VALUES.keys()) + ADDITIONAL_YEARS))
    cur.executemany("INSERT INTO years (year) VALUES (?);", [(y,) for y in all_years])

    # Fetch mapping year -> id for convenience
    cur.execute("SELECT id, year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert metric types
    metrics = [("basic", "millions"), ("dilutive_effect", "millions"), ("diluted", "millions")]
    cur.executemany("INSERT INTO metric_types (name, unit) VALUES (?, ?);", metrics)

    cur.execute("SELECT id, name FROM metric_types;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Helper to insert share metric value
    def add_share_metric(year: int, metric_name: str, value: float):
        cur.execute(
            "INSERT INTO share_metrics (year_id, metric_type_id, value) VALUES (?, ?, ?);",
            (year_id_map[year], metric_id_map[metric_name], value),
        )

    # Insert the *true* values for 2005-2007
    for yr in TRUE_DILUTED_VALUES:
        add_share_metric(yr, "basic", TRUE_BASIC_VALUES[yr])
        add_share_metric(yr, "dilutive_effect", TRUE_DILUTIVE_EFFECT[yr])
        add_share_metric(yr, "diluted", TRUE_DILUTED_VALUES[yr])

    # Insert random but coherent values for the filler years
    random.seed(42)
    for yr in ADDITIONAL_YEARS:
        basic = random.uniform(230, 260)
        dil_effect = random.uniform(1.5, 3.5)
        diluted = round(basic + dil_effect, 1)
        add_share_metric(yr, "basic", round(basic, 1))
        add_share_metric(yr, "dilutive_effect", round(dil_effect, 1))
        add_share_metric(yr, "diluted", diluted)

    # Populate distraction tables with arbitrary numbers
    for yr in all_years:
        yr_id = year_id_map[yr]
        # Stock option activity
        granted = random.uniform(2, 10)
        exercised = random.uniform(0, granted)
        expired = random.uniform(0, granted - exercised)
        cur.execute(
            "INSERT INTO stock_option_activity (year_id, granted, exercised, expired) VALUES (?,?,?,?);",
            (yr_id, round(granted, 2), round(exercised, 2), round(expired, 2)),
        )

        # Treasury share repurchases
        shares = random.uniform(0, 25)
        amount_usd = shares * random.uniform(40, 60)
        cur.execute(
            "INSERT INTO treasury_share_repurchases (year_id, shares, amount_usd) VALUES (?,?,?);",
            (yr_id, round(shares, 2), round(amount_usd, 2)),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB with richer schema.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path for the SQLite database file.")
    args = parser.parse_args()

    db_path = Path(args.output)

    with create_connection(db_path) as conn:
        create_schema(conn)
        insert_reference_data(conn)


if __name__ == "__main__":
    main()
