import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic DB generator for the MAA stock-based compensation scenario.
Compared with the basic generator, we intentionally split information across
multiple tables, add unrelated (distractor) data and store the two end-points
of a range as distinct rows.  This makes the reasoning path longer while
keeping the correct answer accessible.

Schema overview
---------------
1. metrics
   id  | name                  | description
   ----+-----------------------+---------------------------------------------
   INT | TEXT UNIQUE NOT NULL  | TEXT

2. years
   year INTEGER PRIMARY KEY              -- e.g. 2016, 2017, 2018

3. metric_values
   metric_id  INTEGER  NOT NULL
   year       INTEGER  NOT NULL  (foreign-key to years.year)
   bound      TEXT     NOT NULL  -- "min", "max", "single"
   value      REAL     NOT NULL  -- stored as the plain numeric percentage
   PRIMARY KEY(metric_id, year, bound)

4. metric_meta   (purely distractor, not required for the task)
   metric_id  INTEGER
   category   TEXT

The answer can be recovered only after these steps:
  • find the id of the "risk_free_rate" metric in the metrics table,
  • obtain both the "min" and "max" rows for year=2018 from metric_values,
  • compute the arithmetic mean.
"""

RISK_FREE_2018_MIN = 1.61
RISK_FREE_2018_MAX = 2.14


def _create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            bound     TEXT    NOT NULL,   -- "min" | "max" | "single"
            value     REAL    NOT NULL,
            PRIMARY KEY(metric_id, year, bound),
            FOREIGN KEY(metric_id) REFERENCES metrics(id),
            FOREIGN KEY(year)      REFERENCES years(year)
        );
        """
    )

    # Extra table – not needed for solving the task but makes the DB noisier.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_meta (
            metric_id INTEGER NOT NULL,
            category  TEXT,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )
    con.commit()


def _populate_reference_data(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # 1. years
    for y in (2016, 2017, 2018):
        cur.execute("INSERT OR IGNORE INTO years(year) VALUES (?);", (y,))

    # 2. metrics
    metric_names = [
        ("risk_free_rate", "Yield on zero-coupon treasury for valuation horizon"),
        ("dividend_yield", "Cash dividend divided by share price"),
        ("volatility", "Historical share price volatility"),
        ("requisite_service_period", "Required vesting period in years"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO metrics(name, description) VALUES (?, ?);",
        metric_names,
    )

    # Map metric name -> id
    cur.execute("SELECT id, name FROM metrics;")
    id_map = {name: mid for mid, name in cur.fetchall()}

    # 3. metric_values – store ranges as two distinct rows.
    rows = [
        # Risk-free rate ranges
        (id_map["risk_free_rate"], 2018, "min", RISK_FREE_2018_MIN),
        (id_map["risk_free_rate"], 2018, "max", RISK_FREE_2018_MAX),
        (id_map["risk_free_rate"], 2017, "min", 0.65),
        (id_map["risk_free_rate"], 2017, "max", 1.57),
        (id_map["risk_free_rate"], 2016, "min", 0.49),
        (id_map["risk_free_rate"], 2016, "max", 1.27),

        # Dividend yield – stored as a single value (distractor)
        (id_map["dividend_yield"], 2018, "single", 3.884),
        (id_map["dividend_yield"], 2017, "single", 3.573),
        (id_map["dividend_yield"], 2016, "single", 3.634),

        # Volatility – we store min/max for 2018 only (distractor)
        (id_map["volatility"], 2018, "min", 15.05),
        (id_map["volatility"], 2018, "max", 17.18),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO metric_values(metric_id, year, bound, value) VALUES (?, ?, ?, ?);",
        rows,
    )

    # 4. metric_meta – attaches categories (extra noise)
    meta_rows = [
        (id_map["risk_free_rate"], "discount"),
        (id_map["dividend_yield"], "payout"),
        (id_map["volatility"], "risk"),
        (id_map["requisite_service_period"], "vesting"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO metric_meta(metric_id, category) VALUES (?, ?);",
        meta_rows,
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance sqlite database",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # fresh start

    con = sqlite3.connect(str(db_path))
    try:
        _create_schema(con)
        _populate_reference_data(con)
        print(f"Augmented synthetic DB written to {db_path.resolve()}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
