import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a noticeably richer SQLite schema than the
initial version.  The goal is to force an agent to perform a longer reasoning
chain (multiple joins + aggregation) while **still** keeping the correct answer
reachable.

Key design decisions
====================
1. Operating-expenses *per quarter* are stored, not the annual aggregate.
   •    The agent will therefore have to SUM the four quarters to recover the
       2001 annual value of 2.9 B$ (2 900 M$).
2. Growth-rates are stored in a dedicated table keyed by an integer `metric_id`
   instead of the metric name, introducing an additional join.
3. Several *decoy* metrics ("net_income", "total_revenue", …) together with
   their own quarterly figures and growth-rates are added to enlarge the search
   space.
4. A mapping table `fiscal_periods` is introduced so that a second join is
   required just to identify the correct rows for a given (year, quarter).

Schema overview
===============
metrics
    id          INTEGER PK
    name        TEXT UNIQUE               (e.g. "operating_expenses")

fiscal_periods
    id          INTEGER PK
    year        INTEGER                   (e.g. 2001)
    quarter     TEXT                      ("Q1", "Q2", "Q3", "Q4")

metric_values
    metric_id   INTEGER  FK → metrics.id
    period_id   INTEGER  FK → fiscal_periods.id
    amount_millions REAL                 (amount in millions of USD)
    PRIMARY KEY(metric_id, period_id)

growth_factors
    metric_id   INTEGER  FK → metrics.id
    from_year   INTEGER
    to_year     INTEGER
    growth_percent REAL                  (+8.0 means 8 % increase)
    PRIMARY KEY(metric_id, from_year, to_year)

Only the data that is strictly necessary to derive the answer is required, but
plenty of irrelevant rows are inserted to make the environment non-trivial.
"""

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS metrics (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE
            );"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS fiscal_periods (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                year    INTEGER,
                quarter TEXT
            );"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS metric_values (
                metric_id INTEGER,
                period_id INTEGER,
                amount_millions REAL,
                PRIMARY KEY (metric_id, period_id),
                FOREIGN KEY(metric_id)   REFERENCES metrics(id),
                FOREIGN KEY(period_id)   REFERENCES fiscal_periods(id)
            );"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS growth_factors (
                metric_id      INTEGER,
                from_year      INTEGER,
                to_year        INTEGER,
                growth_percent REAL,
                PRIMARY KEY(metric_id, from_year, to_year),
                FOREIGN KEY(metric_id)   REFERENCES metrics(id)
            );"""
    )
    conn.commit()


def _insert_metric(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO metrics(name) VALUES (?);", (name,))
    cur.execute("SELECT id FROM metrics WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def _insert_period(cur: sqlite3.Cursor, year: int, quarter: str) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO fiscal_periods(year, quarter) VALUES (?, ?);",
        (year, quarter),
    )
    cur.execute(
        "SELECT id FROM fiscal_periods WHERE year = ? AND quarter = ?;",
        (year, quarter),
    )
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Insert metrics and remember their IDs
    # ------------------------------------------------------------------
    metrics = {
        "operating_expenses": None,
        "net_income": None,          # decoy
        "total_revenue": None,       # decoy
    }
    for m in metrics.keys():
        metrics[m] = _insert_metric(cur, m)

    # ------------------------------------------------------------------
    # 2. Insert fiscal periods 1999-2001 (Q1-Q4 each)
    # ------------------------------------------------------------------
    period_ids = {}
    for yr in (1999, 2000, 2001):
        for q in ("Q1", "Q2", "Q3", "Q4"):
            period_ids[(yr, q)] = _insert_period(cur, yr, q)

    # ------------------------------------------------------------------
    # 3. Insert metric_values (amounts in *millions*)
    #     Only some rows are essential; others are noise.
    # ------------------------------------------------------------------
    # Operating-expenses 2001 quarterly – must sum to 2 900 M$.
    op_2001_quarters = {
        "Q1": 720.0,
        "Q2": 720.0,
        "Q3": 730.0,
        "Q4": 730.0,
    }
    for q, amount in op_2001_quarters.items():
        cur.execute(
            "INSERT OR REPLACE INTO metric_values(metric_id, period_id, amount_millions) VALUES (?, ?, ?);",
            (metrics["operating_expenses"], period_ids[(2001, q)], amount),
        )

    # A handful of irrelevant rows for other metrics / years.
    import random
    random.seed(42)
    for yr in (2000, 2001):
        for q in ("Q1", "Q2", "Q3", "Q4"):
            # Net income, randomness but consistent
            cur.execute(
                "INSERT OR REPLACE INTO metric_values(metric_id, period_id, amount_millions) VALUES (?, ?, ?);",
                (
                    metrics["net_income"],
                    period_ids[(yr, q)],
                    round(random.uniform(150, 350), 2),
                ),
            )
            # Total revenue
            cur.execute(
                "INSERT OR REPLACE INTO metric_values(metric_id, period_id, amount_millions) VALUES (?, ?, ?);",
                (
                    metrics["total_revenue"],
                    period_ids[(yr, q)],
                    round(random.uniform(1000, 2000), 2),
                ),
            )

    # ------------------------------------------------------------------
    # 4. Insert growth factors – include both needed and decoy entries.
    # ------------------------------------------------------------------
    cur.execute(
        "INSERT OR REPLACE INTO growth_factors(metric_id, from_year, to_year, growth_percent) VALUES (?, ?, ?, ?);",
        (metrics["operating_expenses"], 2000, 2001, 8.0),
    )

    # Decoy growth factors
    cur.execute(
        "INSERT OR REPLACE INTO growth_factors(metric_id, from_year, to_year, growth_percent) VALUES (?, ?, ?, ?);",
        (metrics["net_income"], 2000, 2001, 12.0),
    )
    cur.execute(
        "INSERT OR REPLACE INTO growth_factors(metric_id, from_year, to_year, growth_percent) VALUES (?, ?, ?, ?);",
        (metrics["total_revenue"], 2000, 2001, -3.5),
    )

    conn.commit()


def main(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    create_tables(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB with a richer schema and distractors."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
