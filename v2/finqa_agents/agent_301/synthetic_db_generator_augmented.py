import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a significantly richer SQLite database than the minimal one used in
step-2.  Extra tables, attributes and (mostly irrelevant) rows are added so
that: 
  • Useful information is split across multiple tables.
  • A large amount of distracting data is present.
  • The correct answer (percentage change in "loans reported" from 2012 → 2013)
    is still recoverable, but requires joining tables or multi-step tool calls.

Schema Overview
===============
1. calendar_years
     id          INTEGER  PRIMARY KEY
     year        INTEGER  UNIQUE

2. financial_metrics
     id          INTEGER  PRIMARY KEY
     metric_name TEXT     UNIQUE            -- e.g. "loans reported",
                                           --      "derivative receivables" …

3. metric_values
     year_id     INTEGER  REFERENCES calendar_years(id)
     metric_id   INTEGER  REFERENCES financial_metrics(id)
     amount_millions REAL
     PRIMARY KEY (year_id, metric_id)

4. metric_aliases  (intentionally adds noise)
     id          INTEGER PRIMARY KEY
     metric_id   INTEGER REFERENCES financial_metrics(id)
     alias       TEXT                    -- alternative wording seen in reports

5. notes   (irrelevant for the computation, pure distractor)
     id          INTEGER PRIMARY KEY
     year_id     INTEGER REFERENCES calendar_years(id)
     note_text   TEXT

Inserted Data
=============
• calendar_years : 2010-2015 inclusive.
• financial_metrics : 10 different metrics.  Only one of them ("loans reported")
  is required to answer the task.
• metric_values :
      "loans reported" for 2012 = 313_183
      "loans reported" for 2013 = 321_564
  All other (metric, year) combinations receive random but reasonable values.
• metric_aliases : a handful of aliases for each metric to confuse the agent.

The resulting database file is written to the path provided via the
`--output` argument (default: synthetic_finance.db).
"""

RANDOM_SEED = 42  # reproducibility of the distractor numbers

METRICS: List[str] = [
    "loans reported",           # the ONLY metric relevant for the task
    "loans retained",
    "loans held-for-sale",
    "loans at fair value",
    "derivative receivables",
    "receivables from customers and other",
    "total wholesale credit-related assets",
    "lending-related commitments",
    "total wholesale credit exposure",
    "credit portfolio management derivatives net notional",
]

ALIASES: List[Tuple[str, List[str]]] = [
    ("loans reported", ["reported loans", "loans 2013 reported"]),
    ("loans retained", ["retained loans"]),
    ("loans held-for-sale", ["HFS loans", "loans HFS"]),
    ("loans at fair value", ["fair value loans"]),
    ("derivative receivables", ["deriv. receivables"]),
    ("receivables from customers and other", ["customer receivables"]),
    ("total wholesale credit-related assets", ["total credit assets"]),
    ("lending-related commitments", ["lending commitments"]),
    ("total wholesale credit exposure", ["total credit exposure"]),
    ("credit portfolio management derivatives net notional", ["CPM derivatives net"]),
]

YEARS: List[int] = list(range(2010, 2016))  # 2010-2015 inclusive


def create_database(db_path: str):
    # Wipe any existing file so runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    random.seed(RANDOM_SEED)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE calendar_years (
            id   INTEGER PRIMARY KEY,
            year INTEGER UNIQUE
        );

        CREATE TABLE financial_metrics (
            id          INTEGER PRIMARY KEY,
            metric_name TEXT UNIQUE
        );

        CREATE TABLE metric_values (
            year_id        INTEGER,
            metric_id      INTEGER,
            amount_millions REAL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES calendar_years(id),
            FOREIGN KEY (metric_id) REFERENCES financial_metrics(id)
        );

        CREATE TABLE metric_aliases (
            id        INTEGER PRIMARY KEY,
            metric_id INTEGER,
            alias     TEXT,
            FOREIGN KEY (metric_id) REFERENCES financial_metrics(id)
        );

        CREATE TABLE notes (
            id       INTEGER PRIMARY KEY,
            year_id  INTEGER,
            note_text TEXT,
            FOREIGN KEY (year_id) REFERENCES calendar_years(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate calendar_years
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO calendar_years (year) VALUES (?);",
        [(y,) for y in YEARS],
    )

    # Fetch year_id mapping for later use
    cur.execute("SELECT id, year FROM calendar_years;")
    year_id_map = {year: year_id for year_id, year in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate financial_metrics
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO financial_metrics (metric_name) VALUES (?);",
        [(m,) for m in METRICS],
    )

    # Fetch metric_id mapping
    cur.execute("SELECT id, metric_name FROM financial_metrics;")
    metric_id_map = {name: m_id for m_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate metric_values with random data, ensuring ground-truth for
    #   * loans reported (2012, 2013)
    # ------------------------------------------------------------------
    rows = []
    for year in YEARS:
        for metric in METRICS:
            # specific ground-truth overrides for the target metric
            if metric == "loans reported" and year in (2012, 2013):
                amount = 313_183.0 if year == 2012 else 321_564.0
            else:
                # generate a distractor value. Keep scale similar to millions.
                amount = float(random.randint(10_000, 900_000))
            rows.append((year_id_map[year], metric_id_map[metric], amount))

    cur.executemany(
        "INSERT INTO metric_values (year_id, metric_id, amount_millions) VALUES (?,?,?);",
        rows,
    )

    # ------------------------------------------------------------------
    # Populate metric_aliases for each metric (noise)
    # ------------------------------------------------------------------
    alias_rows = []
    for metric, alias_list in ALIASES:
        m_id = metric_id_map[metric]
        for alias in alias_list:
            alias_rows.append((m_id, alias))
    cur.executemany(
        "INSERT INTO metric_aliases (metric_id, alias) VALUES (?,?);",
        alias_rows,
    )

    # ------------------------------------------------------------------
    # Add random notes (pure distraction)
    # ------------------------------------------------------------------
    lorem = "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor."
    note_rows = [
        (year_id_map[y], f"{lorem} ({y})") for y in YEARS for _ in range(3)
    ]
    cur.executemany(
        "INSERT INTO notes (year_id, note_text) VALUES (?,?);",
        note_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for the JPMorgan scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database file",
    )
    args = parser.parse_args()
    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
