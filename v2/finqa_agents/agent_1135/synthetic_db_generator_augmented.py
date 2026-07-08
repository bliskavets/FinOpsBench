import argparse
import os
import sqlite3
from datetime import datetime


###############################################################################
# Synthetic (augmented) finance DB generator
###############################################################################
# This file creates a more elaborate SQLite schema than the initial generator
# so that retrieving the relevant values requires an additional level of
# indirection (i.e. joining tables or performing two queries instead of one).
#
# Schema overview
# ---------------
# 1. metrics  – master table that enumerates all available cash-flow metrics
#               (e.g. adjusted_consolidated, non_tower, tower, etc.).
# 2. periods  – master table that describes reporting periods (length in
#               months + period end date).
# 3. cash_flows – fact table holding the (metric, period) → value mapping.
#
# The answer to the task can still be derived *exclusively* from data stored in
# these tables, however the presence of additional metrics/periods is intended
# to increase distractors and therefore overall task complexity.
###############################################################################


def _create_schema(cur: sqlite3.Cursor):
    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS cash_flows;
        DROP TABLE IF EXISTS periods;
        DROP TABLE IF EXISTS metrics;
        """
    )

    # Dimension table – metrics
    cur.execute(
        """
        CREATE TABLE metrics (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    # Dimension table – reporting periods
    cur.execute(
        """
        CREATE TABLE periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            months      INTEGER NOT NULL,             -- e.g. 3, 12
            period_end  TEXT    NOT NULL,             -- ISO date (YYYY-MM-DD)
            CHECK (months IN (3,6,9,12))
        );
        """
    )

    # Fact table – cash-flow numbers (stored in thousands USD)
    cur.execute(
        """
        CREATE TABLE cash_flows (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            period_id  INTEGER NOT NULL,
            value      INTEGER NOT NULL,              -- in thousands USD
            FOREIGN KEY (metric_id) REFERENCES metrics(id),
            FOREIGN KEY (period_id) REFERENCES periods(id),
            UNIQUE(metric_id, period_id)
        );
        """
    )


def _populate_tables(cur: sqlite3.Cursor):
    """Insert both relevant and distracting data rows."""

    # ------------------------------------------------------------------
    # 1. Metrics
    # ------------------------------------------------------------------
    metric_rows = [
        ("adjusted_consolidated", "Adjusted consolidated cash flow"),
        ("non_tower", "Cash flow not attributable to tower operations"),
        ("tower", "Tower cash flow"),
        ("capex", "Capital expenditures"),
        ("ebitda", "Earnings before interest, taxes, depreciation and amortisation"),
    ]
    cur.executemany("INSERT INTO metrics (name, description) VALUES (?, ?)", metric_rows)

    # Fetch metric IDs into a helper dict for convenience
    cur.execute("SELECT id, name FROM metrics")
    metric_id = {name: mid for (mid, name) in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2. Periods
    # ------------------------------------------------------------------
    period_rows = [
        (12, "2006-12-31"),  # id will be 1
        (3, "2006-12-31"),   # id will be 2
        (12, "2005-12-31"),  # id will be 3 (distractor)
        (12, "2007-12-31"),  # id will be 4 (future period)
    ]
    cur.executemany("INSERT INTO periods (months, period_end) VALUES (?, ?)", period_rows)

    # Fetch period IDs
    cur.execute("SELECT id, months, period_end FROM periods")
    period_id = {(m, d): pid for (pid, m, d) in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3. Cash-flow facts
    # ------------------------------------------------------------------
    cash_flow_rows = [
        # -----------------  RELEVANT ROWS  -----------------
        # Adjusted consolidated CF – 12 months ended 2006-12-31
        (metric_id["adjusted_consolidated"], period_id[(12, "2006-12-31")], 607_928),
        # Non-tower CF – 12 months ended 2006-12-31
        (metric_id["non_tower"], period_id[(12, "2006-12-31")], -22_614),

        # -----------------  DISTRACTOR ROWS  -----------------
        # Same metrics but different periods (not needed for the answer)
        (metric_id["adjusted_consolidated"], period_id[(12, "2005-12-31")], 580_000),
        (metric_id["non_tower"], period_id[(12, "2005-12-31")], -18_500),

        (metric_id["adjusted_consolidated"], period_id[(12, "2007-12-31")], 620_100),
        (metric_id["non_tower"], period_id[(12, "2007-12-31")], -25_000),

        # Other metrics for various periods
        (metric_id["tower"], period_id[(3, "2006-12-31")], 157_311),
        (metric_id["tower"], period_id[(12, "2006-12-31")], 612_366),
        (metric_id["capex"], period_id[(12, "2006-12-31")], -120_000),
        (metric_id["ebitda"], period_id[(12, "2006-12-31")], 800_500),
    ]
    cur.executemany(
        "INSERT INTO cash_flows (metric_id, period_id, value) VALUES (?, ?, ?)",
        cash_flow_rows,
    )


def create_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _populate_tables(cur)
        conn.commit()


###############################################################################
# Entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic finance database generated at {args.output} ({datetime.now().isoformat(timespec='seconds')})")


if __name__ == "__main__":
    main()
