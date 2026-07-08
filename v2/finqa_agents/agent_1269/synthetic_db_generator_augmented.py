import argparse
import os
import sqlite3
from random import uniform, randint

"""
Augmented synthetic-database generator for the market-risk scenario.

Compared with the minimal database produced in *synthetic_db_generator.py*,
this version adds several extra tables, surrogate keys, foreign-key links and
irrelevant (distractor) data so that an agent must navigate a less obvious
schema.  Nevertheless, the factual numbers that matter for answering the
question – interest-income amounts for fiscal years 2017 & 2018 – remain
present (albeit indirectly) and consistent with the original ground-truth.

Schema (high-level overview)
============================
metrics
  metric_id INTEGER PK
  metric_name TEXT UNIQUE  – e.g. "interest_income", "revenue", ...
  description TEXT

metric_values
  metric_id  INTEGER  FK → metrics(metric_id)
  fiscal_year INTEGER
  amount      REAL        – value in millions of USD
  unit        TEXT        – always "USD" for our purposes
  notes       TEXT
  PRIMARY KEY (metric_id, fiscal_year)

quarters          -- purely distractor; not needed for the answer
  quarter_id INTEGER PK
  fiscal_year INTEGER
  quarter      INTEGER 1-4
  start_date   TEXT      – ISO date
  end_date     TEXT

quarterly_metric_values  -- derived numbers that add noise
  quarter_id  INTEGER FK → quarters(quarter_id)
  metric_id   INTEGER FK → metrics(metric_id)
  amount      REAL
  PRIMARY KEY (quarter_id, metric_id)

interest_income_breakdown  -- another distractor table
  fiscal_year INTEGER
  source      TEXT          – e.g. "domestic", "foreign"
  amount      REAL          – subtotals summing roughly to the annual figure
  PRIMARY KEY (fiscal_year, source)
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

###########################################################################
# Schema creation helpers
###########################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            metric_id   INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            unit        TEXT    NOT NULL DEFAULT 'USD',
            notes       TEXT,
            PRIMARY KEY (metric_id, fiscal_year),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # Distractor tables ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarters (
            quarter_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            quarter     INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            start_date  TEXT,
            end_date    TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_metric_values (
            quarter_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            PRIMARY KEY (quarter_id, metric_id),
            FOREIGN KEY (quarter_id) REFERENCES quarters(quarter_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_income_breakdown (
            fiscal_year INTEGER NOT NULL,
            source      TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (fiscal_year, source)
        );
        """
    )

    conn.commit()

###########################################################################
# Data population helpers
###########################################################################

def insert_metric(cur, name: str, description: str) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO metrics(metric_name, description) VALUES (?, ?);",
        (name, description),
    )
    cur.execute("SELECT metric_id FROM metrics WHERE metric_name = ?;", (name,))
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Metrics definition (one of them – interest income – is the key).
    # ------------------------------------------------------------------
    interest_income_id = insert_metric(
        cur,
        "interest_income",
        "Interest income earned during the fiscal year (in millions of USD).",
    )
    revenue_id = insert_metric(cur, "revenue", "Total revenue – distractor metric.")
    ebitda_id = insert_metric(cur, "ebitda", "EBITDA – distractor metric.")

    # ------------------------------------------------------------------
    # Annual metric values – ONLY these numbers truly matter for the task.
    # ------------------------------------------------------------------
    metric_rows = [
        # (metric_id, fiscal_year, amount)
        (interest_income_id, 2017, 19.4),
        (interest_income_id, 2018, 21.8),

        # Noise for other metrics & years
        (revenue_id, 2017, 5235.0),
        (revenue_id, 2018, 5770.0),
        (revenue_id, 2016, 4999.0),
        (ebitda_id, 2017, 1020.0),
        (ebitda_id, 2018, 1105.0),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO metric_values(metric_id, fiscal_year, amount) VALUES (?, ?, ?);",
        metric_rows,
    )

    # ------------------------------------------------------------------
    # Populate quarterly tables with synthetic, irrelevant data to create
    # additional paths and potential distractions for agents.
    # ------------------------------------------------------------------
    def create_quarters_for_year(year: int):
        q_ids = []
        for q in range(1, 5):
            cur.execute(
                "INSERT INTO quarters(fiscal_year, quarter, start_date, end_date) VALUES (?, ?, ?, ?);",
                (
                    year,
                    q,
                    f"{year}-{(q-1)*3+1:02d}-01",
                    f"{year}-{q*3:02d}-30",
                ),
            )
            q_ids.append(cur.lastrowid)
        return q_ids

    # Generate quarters for 2016-2019
    for yr in range(2016, 2020):
        qids = create_quarters_for_year(yr)
        for qid in qids:
            # Noise: random revenue / ebitda numbers
            for mid in (revenue_id, ebitda_id):
                amt = round(uniform(100.0, 2000.0), 2)
                cur.execute(
                    "INSERT INTO quarterly_metric_values(quarter_id, metric_id, amount) VALUES (?, ?, ?);",
                    (qid, mid, amt),
                )
            # For interest income we'll insert quarters that sum (approximately)
            # to the annual figure just to keep the DB coherent (still noise).
            fiscal_year = int(cur.execute("SELECT fiscal_year FROM quarters WHERE quarter_id = ?;", (qid,)).fetchone()[0])
            if fiscal_year in (2017, 2018):
                annual = 19.4 if fiscal_year == 2017 else 21.8
                q_amt = round(annual / 4 + uniform(-0.5, 0.5), 2)
                cur.execute(
                    "INSERT INTO quarterly_metric_values(quarter_id, metric_id, amount) VALUES (?, ?, ?);",
                    (qid, interest_income_id, q_amt),
                )

    # ------------------------------------------------------------------
    # Interest-income breakdown (domestic vs. foreign) – distractor.
    # ------------------------------------------------------------------
    for yr, annual in ((2017, 19.4), (2018, 21.8)):
        domestic = round(annual * uniform(0.4, 0.7), 2)
        foreign = round(annual - domestic, 2)
        cur.executemany(
            "INSERT INTO interest_income_breakdown(fiscal_year, source, amount) VALUES (?, ?, ?);",
            [(yr, "domestic", domestic), (yr, "foreign", foreign)],
        )

    conn.commit()

###########################################################################
# Driver
###########################################################################

def generate_database(output_path: str = DEFAULT_DB_PATH):
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database that contains distractor data."
    )
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to the SQLite DB to create.")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database successfully written to {args.output}")
