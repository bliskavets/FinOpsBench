import argparse
import sqlite3
import os

"""
Synthetic database generator for the initial (non-augmented) environment.
The database captures just enough information – but not more – for an agent
(or a piece of deterministic code) to derive the answer to the question:
"How much were investment advisory revenues in 2007, in millions of dollars?"

We purposefully do NOT store the 2007 revenue figure.  Instead, the required
value can be obtained in (at least) two hops:
  1. Look up the 2008 revenue for the metric "investment_advisory_revenue".
     This figure is stored in BILLIONS of dollars.
  2. Look up the absolute change ("delta") between 2007 and 2008 for the same
     metric.  This figure is stored in MILLIONS of dollars and, because 2008
     was a DECREASE relative to 2007, is recorded with a negative sign.
  3. Convert units as necessary and add the delta back to the 2008 figure to
     back-out the 2007 amount, expressed in millions of dollars.

The schema is deliberately small but non-trivial:

Table: financial_metrics
  - year            INTEGER
  - metric          TEXT            -- e.g. "investment_advisory_revenue"
  - value           REAL            -- numeric figure (float)
  - unit            TEXT            -- "billion" | "million" | etc.

Table: yearly_metric_deltas
  - from_year       INTEGER         -- the earlier year (e.g. 2007)
  - to_year         INTEGER         -- the later year  (e.g. 2008)
  - metric          TEXT            -- same namespace as above
  - delta_value     REAL            -- numeric delta relative to *from_year*
  - unit            TEXT            -- unit of delta ("million", "percent", ...)
"""

def generate_db(db_path: str):
    # Remove existing db if present to ensure idempotency during testing.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Metrics for the year 2008
    #    According to the scenario, investment advisory revenues were
    #    $1.76 billion in 2008.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            year    INTEGER,
            metric  TEXT,
            value   REAL,
            unit    TEXT,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the 2008 revenue, stored in BILLIONS.
    cur.execute(
        """
        INSERT INTO financial_metrics (year, metric, value, unit)
        VALUES (?, ?, ?, ?);
        """,
        (
            2008,
            "investment_advisory_revenue",
            1.76,       # billions of dollars
            "billion",
        ),
    )

    # ------------------------------------------------------------------
    # 2. Year-over-year delta between 2007 and 2008
    #    The scenario states: "investment advisory revenues decreased 6.3%,
    #    or $118 million, to $1.76 billion in 2008".  The absolute (signed)
    #    delta is therefore –118 million.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE yearly_metric_deltas (
            from_year   INTEGER,
            to_year     INTEGER,
            metric      TEXT,
            delta_value REAL,
            unit        TEXT,
            PRIMARY KEY (from_year, to_year, metric)
        );
        """
    )

    cur.execute(
        """
        INSERT INTO yearly_metric_deltas (from_year, to_year, metric, delta_value, unit)
        VALUES (?, ?, ?, ?, ?);
        """,
        (
            2007,
            2008,
            "investment_advisory_revenue",
            -118.0,     # negative because 2008 < 2007
            "million",
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
