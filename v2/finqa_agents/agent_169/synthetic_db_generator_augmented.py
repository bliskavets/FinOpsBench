import argparse
import sqlite3
from pathlib import Path

"""
This **augmented** database generator builds on the minimal version that
contained a single table with two rows.  The aim here is to make the data
model richer and therefore force an agent to navigate a slightly more complex
schema to reach the same factual answer.

Schema overview (all **synthetic**):

1. plan
   ── plan_id      INTEGER  PRIMARY KEY
   ── name         TEXT     UNIQUE, e.g. "401(k) Salary Deferral Program"
   ── category     TEXT     (retirement, equity_compensation, …)

2. metric_type
   ── metric_id    INTEGER  PRIMARY KEY
   ── name         TEXT     UNIQUE, e.g. "contribution_expense"
   ── unit         TEXT     Convenience / metadata only

3. plan_metrics
   ── plan_id      INTEGER  ↦ plan(plan_id)
   ── metric_id    INTEGER  ↦ metric_type(metric_id)
   ── fiscal_year  INTEGER
   ── amount       REAL     (expressed in the unit specified by metric_type)
   ── PRIMARY KEY (plan_id, metric_id, fiscal_year)

The data that actually matters for the task are the rows where:
  • plan.name  == "401(k) Salary Deferral Program"
  • metric.name == "contribution_expense"
  • fiscal_year ∈ {2005, 2006}

Everything else (extra plans, years, metrics) is *distractor* content meant to
increase the search space for an LLM-driven agent.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables so the generator is idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS plan_metrics;
        DROP TABLE IF EXISTS plan;
        DROP TABLE IF EXISTS metric_type;
        """
    )

    # Create the new, richer schema.
    cur.executescript(
        """
        CREATE TABLE plan (
            plan_id     INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT
        );

        CREATE TABLE metric_type (
            metric_id   INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            unit        TEXT
        );

        CREATE TABLE plan_metrics (
            plan_id     INTEGER,
            metric_id   INTEGER,
            fiscal_year INTEGER,
            amount      REAL,
            PRIMARY KEY (plan_id, metric_id, fiscal_year),
            FOREIGN KEY (plan_id)   REFERENCES plan(plan_id),
            FOREIGN KEY (metric_id) REFERENCES metric_type(metric_id)
        );
        """
    )
    conn.commit()


def _populate_reference_data(conn: sqlite3.Connection):
    """Insert reference rows for plans and metric types."""
    cur = conn.cursor()

    plans = [
        (1, "401(k) Salary Deferral Program", "retirement"),
        (2, "Employee Stock Purchase Plan", "equity_compensation"),
        (3, "Defined Benefit Pension", "retirement"),
    ]
    cur.executemany("INSERT INTO plan (plan_id, name, category) VALUES (?, ?, ?)", plans)

    metrics = [
        (1, "contribution_expense", "million_usd"),
        (2, "total_assets", "million_usd"),
        (3, "participant_count", "integer"),
    ]
    cur.executemany("INSERT INTO metric_type (metric_id, name, unit) VALUES (?, ?, ?)", metrics)

    conn.commit()


def _populate_plan_metrics(conn: sqlite3.Connection):
    """Insert synthetic metric data, including **distractors**."""
    cur = conn.cursor()

    rows = []

    # Helper lambdas to keep the code tidy.
    def contribution(plan_id, year, amount):
        rows.append((plan_id, 1, year, amount))  # metric_id == 1 (contribution_expense)

    def assets(plan_id, year, amount):
        rows.append((plan_id, 2, year, amount))  # metric_id == 2 (total_assets)

    def participants(plan_id, year, count):
        rows.append((plan_id, 3, year, count))   # metric_id == 3 (participant_count)

    # ---------- True signal (401(k) contribution expense) ------------------
    contribution(1, 2004, 4.8)
    contribution(1, 2005, 5.2)
    contribution(1, 2006, 5.7)
    contribution(1, 2007, 5.7)
    contribution(1, 2008, 6.1)

    # ---------- Distractor: other metrics for the 401(k) plan --------------
    assets(1, 2005, 250.0)
    assets(1, 2006, 310.0)
    participants(1, 2005, 1200)
    participants(1, 2006, 1250)

    # ---------- Distractor: ESPP plan (plan_id 2) ---------------------------
    contribution(2, 2005, 0.4)   # Not needed for our task
    contribution(2, 2006, 0.0)
    assets(2, 2005, 90.0)
    assets(2, 2006, 110.0)

    # ---------- Distractor: Defined Benefit Pension (plan_id 3) ------------
    contribution(3, 2005, 8.0)
    contribution(3, 2006, 9.5)

    # Bulk insert.
    cur.executemany(
        "INSERT INTO plan_metrics (plan_id, metric_id, fiscal_year, amount) VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB (SQLite).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        _create_schema(conn)
        _populate_reference_data(conn)
        _populate_plan_metrics(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
