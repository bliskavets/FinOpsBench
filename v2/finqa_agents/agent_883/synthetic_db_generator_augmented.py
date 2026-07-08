import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
This augmented generator builds a richer SQLite schema intended to make the
information-retrieval path longer and noisier for an LLM agent.  The *correct*
answer can still be determined, but it requires the agent (via tools that will
be supplied in the next step) to:
    1. Identify the *final / audited* yearly report for the fiscal year.
    2. Find the metric ID that corresponds to the textual metric name
       ("total_deposits").  Several plausible-looking but irrelevant metrics
       are also present to act as decoys.
    3. Join those results to the value table to obtain the monetary amount in
       millions of USD.

Key design choices for additional complexity:
  • Multiple report *versions* per year (e.g. "prelim", "audited").  Only the
    row flagged is_final = 1 should be used.
  • Extra fiscal years (2014-2019) so the agent has to filter correctly.
  • A wider set of metrics – many of which are *not* needed for the current
    question.
  • Randomised (but plausible) numeric values for non-answer rows so that lazy
    heuristics (e.g. choosing MIN or MAX) are likely to fail.

The *essential* truth we must preserve is:
    total_deposits 2016  = 187_163 (in millions)
    total_deposits 2017  = 184_896 (in millions)
All other numbers are synthetic noise.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def exec_script(conn: sqlite3.Connection, sql: str):
    """Execute a multi-statement SQL script."""
    cur = conn.cursor()
    cur.executescript(sql)
    conn.commit()


# ---------------------------------------------------------------------------
# Core builder
# ---------------------------------------------------------------------------

def build_database(db_path: str = DB_DEFAULT_PATH):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    if os.path.exists(db_path):
        os.remove(db_path)  # start fresh each time

    with sqlite3.connect(db_path) as conn:
        # Enable FK for cleanliness
        conn.execute("PRAGMA foreign_keys = ON;")

        # ------------------------------------------------------------------
        # Schema
        # ------------------------------------------------------------------
        schema_sql = """
        CREATE TABLE metrics (
            metric_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name     TEXT UNIQUE NOT NULL,
            category        TEXT
        );

        CREATE TABLE yearly_reports (
            report_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            version     TEXT NOT NULL,  -- e.g. 'prelim', 'audited'
            is_final    INTEGER NOT NULL CHECK (is_final IN (0,1))
        );

        CREATE TABLE metric_values (
            value_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id    INTEGER NOT NULL REFERENCES yearly_reports(report_id),
            metric_id    INTEGER NOT NULL REFERENCES metrics(metric_id),
            amount_mil   REAL NOT NULL
        );
        """
        exec_script(conn, schema_sql)

        # ------------------------------------------------------------------
        # Populate dimension tables
        # ------------------------------------------------------------------
        metrics = [
            ("total_deposits", "liquidity"),
            ("client_deposits", "liquidity"),
            ("wholesale_cds", "funding"),
            ("total_assets", "balance_sheet"),
            ("total_liabilities", "balance_sheet"),
            ("net_income", "profitability"),
            ("operating_expenses", "profitability"),
            ("return_on_equity", "ratios"),
        ]
        conn.executemany(
            "INSERT INTO metrics (metric_name, category) VALUES (?, ?);", metrics
        )

        # Map name → id for convenience in Python
        cur = conn.execute("SELECT metric_id, metric_name FROM metrics;")
        metric_id_map = {name: mid for mid, name in cur.fetchall()}

        # Years to include (w/ noise years)
        years = list(range(2014, 2020))

        # Insert two versions per year: a preliminary (is_final=0) and an audited (is_final=1)
        report_rows: List[Tuple[int, str, int]] = []
        for yr in years:
            report_rows.append((yr, "prelim", 0))
            report_rows.append((yr, "audited", 1))
        conn.executemany(
            "INSERT INTO yearly_reports (fiscal_year, version, is_final) VALUES (?, ?, ?);",
            report_rows,
        )

        # Map (year, version) → report_id
        cur = conn.execute("SELECT report_id, fiscal_year, version FROM yearly_reports;")
        report_id_map = {(row[1], row[2]): row[0] for row in cur.fetchall()}

        # ------------------------------------------------------------------
        # Populate fact table with values
        # ------------------------------------------------------------------
        value_rows: List[Tuple[int, int, float]] = []

        random.seed(42)

        for yr in years:
            for metric_name in metric_id_map.keys():
                # Decide nominal amount
                if metric_name == "total_deposits" and yr in (2016, 2017):
                    amount = 187_163.0 if yr == 2016 else 184_896.0
                else:
                    # Generate plausible random amount (in millions)
                    base = random.uniform(50_000, 300_000)
                    # Small drift by year so that adjacent years look correlated
                    amount = base * (1 + 0.03 * (yr - 2014))

                for version in ("prelim", "audited"):
                    # For preliminary numbers add small perturbation so that
                    # they differ from audited and serve as red herrings
                    final_amount = amount
                    if version == "prelim":
                        final_amount *= random.uniform(0.98, 1.02)
                    value_rows.append(
                        (
                            report_id_map[(yr, version)],
                            metric_id_map[metric_name],
                            round(final_amount, 2),
                        )
                    )

        conn.executemany(
            "INSERT INTO metric_values (report_id, metric_id, amount_mil) VALUES (?, ?, ?);",
            value_rows,
        )
        conn.commit()

        # ------------------------------------------------------------------
        # Sanity check (optional): ensure answer-critical rows exist.
        # ------------------------------------------------------------------
        critical_check_sql = """
            SELECT mv.amount_mil
              FROM metric_values mv
              JOIN yearly_reports yr ON yr.report_id = mv.report_id
              JOIN metrics m  ON m.metric_id = mv.metric_id
             WHERE yr.fiscal_year = ?
               AND yr.is_final  = 1
               AND m.metric_name = 'total_deposits';
        """
        amounts = [row[0] for row in conn.execute(critical_check_sql, (2016,))]
        assert len(amounts) == 1 and abs(amounts[0] - 187_163.0) < 1e-3, "2016 value corrupted"

        amounts = [row[0] for row in conn.execute(critical_check_sql, (2017,))]
        assert len(amounts) == 1 and abs(amounts[0] - 184_896.0) < 1e-3, "2017 value corrupted"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance DB generated at {args.output}")


if __name__ == "__main__":
    main()
