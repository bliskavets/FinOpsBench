import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
======================================
This script builds a *richer* SQLite database for the same financial
scenario, but the schema is intentionally more complex than in the
initial environment.  The goal is to lengthen the reasoning path that an
agent has to follow.

Schema Overview
---------------
1. metrics
   * metric_id  (PK)
   * name        – the human-readable metric description

2. metric_values
   * value_id   (PK)
   * metric_id  (FK → metrics.metric_id)
   * fiscal_year
   * amount     – stored in **whole millions** (same sign semantics as the
                   original table)

3. departments (distractor)
   * dept_id (PK) , name

4. quarterly_metric_values (distractor)
   * q_value_id (PK)
   * metric_id , fiscal_year , fiscal_quarter (1-4) , amount

5. footnotes (distractor)
   * note_id (PK) , metric_id , note_text

Only tables (1) and (2) are required to answer the target question, but
additional tables/rows create noise.

Populated Data
--------------
* The target metric "change in unrealized gains on derivative instruments"
  is inserted for the fiscal years 2005-2007 with values 8, ‑1 and ‑3
  respectively.
* A variety of *other* metrics and random yearly data (2000-2010) are
  generated to increase DB size and potential agent confusion.

The database is written to the path provided via --output (defaults to
"synthetic_finance.db").  If a file already exists at that location it
will be deleted first so the script is idempotent.
"""

def _ensure_fresh_db(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metric_values (
            value_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id   INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount      INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );

        -- The following tables are NOT required for answering the
        -- question; they are present purely to add complexity.
        CREATE TABLE departments (
            dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL
        );

        CREATE TABLE quarterly_metric_values (
            q_value_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id      INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4),
            amount         INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );

        CREATE TABLE footnotes (
            note_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            note_text  TEXT,
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )


def _insert_primary_metric(cur: sqlite3.Cursor):
    target_name = "change in unrealized gains on derivative instruments"

    # Insert the metric row and fetch its new id
    cur.execute("INSERT INTO metrics (name) VALUES (?)", (target_name,))
    metric_id = cur.lastrowid

    # Known values from the scenario table (units: millions)
    data: List[Tuple[int, int]] = [
        (2005, 8),
        (2006, -1),
        (2007, -3),
    ]
    cur.executemany(
        "INSERT INTO metric_values (metric_id, fiscal_year, amount) VALUES (?, ?, ?)",
        [(metric_id, year, amt) for year, amt in data],
    )

    # Add a meaningless footnote for flavour
    cur.execute(
        "INSERT INTO footnotes (metric_id, note_text) VALUES (?, ?)",
        (metric_id, "Amounts represent year-over-year unrealised movements.")
    )


def _insert_distractor_metrics(cur: sqlite3.Cursor):
    random.seed(42)
    distractor_names = [
        "changes in fair value of derivatives",
        "adjustment for net gains realised and included in net income",
        "interest rate swap valuation adjustment",
        "currency translation adjustment",
        "hedge effectiveness ratio",
    ]

    for name in distractor_names:
        cur.execute("INSERT INTO metrics (name) VALUES (?)", (name,))
        m_id = cur.lastrowid

        # Populate random yearly data between 2000–2010
        for yr in range(2000, 2011):
            amount = random.randint(-20, 20)
            cur.execute(
                "INSERT INTO metric_values (metric_id, fiscal_year, amount) VALUES (?, ?, ?)",
                (m_id, yr, amount),
            )

            # Also create some quarterly noise
            for q in range(1, 5):
                q_amount = amount + random.randint(-5, 5)
                cur.execute(
                    "INSERT INTO quarterly_metric_values (metric_id, fiscal_year, fiscal_quarter, amount)"
                    " VALUES (?, ?, ?, ?)",
                    (m_id, yr, q, q_amount),
                )

        # Every so often add a footnote
        cur.execute(
            "INSERT INTO footnotes (metric_id, note_text) VALUES (?, ?)",
            (m_id, f"Synthetic footnote for {name}")
        )

    # Create some dummy departments (completely irrelevant)
    for dept_name in ["Treasury", "Risk", "Accounting", "Tax"]:
        cur.execute("INSERT INTO departments (name) VALUES (?)", (dept_name,))


def create_augmented_db(db_path: str):
    _ensure_fresh_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _insert_primary_metric(cur)
        _insert_distractor_metrics(cur)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
