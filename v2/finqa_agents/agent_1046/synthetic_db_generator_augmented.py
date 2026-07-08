import argparse
import os
import sqlite3
import random

"""-------------------------------------------------------------------------
Synthetic Database Generator — AUGMENTED VERSION
-------------------------------------------------------------------------
This script creates a richer / noisier SQLite database that models several
public companies, multiple financial metrics and multi-year observations.
Only *one* particular slice of this data set (Humana Inc. – metric
"weighted_avg_grant_date_fair_value" – years 2006 & 2007) is required to
answer the evaluation question, but plenty of additional / distracting
information is inserted to increase reasoning complexity for an autonomous
agent.
-------------------------------------------------------------------------"""

DEFAULT_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec(cur: sqlite3.Cursor, sql: str, params: tuple | None = None):
    """Tiny helper for executing SQL statements with optional parameters."""
    if params is None:
        cur.execute(sql)
    else:
        cur.execute(sql, params)


def generate_augmented_db(db_path: str = DEFAULT_DB_PATH):
    # Start from a clean slate each time the generator is invoked
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Schema definition
    # ------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        )
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        )
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE company_metrics (
            company_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL    NOT NULL,
            PRIMARY KEY (company_id, metric_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        )
        """,
    )

    # ------------------------------------------------------------------
    # 2. Insert static dimension data (companies & metrics)
    # ------------------------------------------------------------------
    companies = [
        "Humana Inc.",
        "OtherCo",  # noise
        "Big Finance Corp",  # more noise
    ]
    for name in companies:
        _exec(cur, "INSERT INTO companies (name) VALUES (?)", (name,))

    metrics = [
        "weighted_avg_grant_date_fair_value",
        "intrinsic_value_of_options_exercised",
        "cash_received_from_option_exercise",
        "comp_expense_unrecognized",
    ]
    for name in metrics:
        _exec(cur, "INSERT INTO metrics (name) VALUES (?)", (name,))

    # Build index helpers to avoid extra SQL look-ups later on
    cur.execute("SELECT company_id, name FROM companies")
    company_id_by_name = {n: cid for cid, n in cur.fetchall()}
    cur.execute("SELECT metric_id, name FROM metrics")
    metric_id_by_name = {n: mid for mid, n in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3. Insert factual data required for the correct answer (Humana)
    # ------------------------------------------------------------------
    humana_id = company_id_by_name["Humana Inc."]
    w_avg_metric_id = metric_id_by_name["weighted_avg_grant_date_fair_value"]

    required_rows = [
        (humana_id, w_avg_metric_id, 2005, 32.81),
        (humana_id, w_avg_metric_id, 2006, 54.36),
        (humana_id, w_avg_metric_id, 2007, 63.59),
    ]
    cur.executemany(
        """
        INSERT INTO company_metrics (company_id, metric_id, year, value)
        VALUES (?, ?, ?, ?)
        """,
        required_rows,
    )

    # ------------------------------------------------------------------
    # 4. Insert LOTS of additional noise rows to make the environment more
    #    challenging for an agent.
    # ------------------------------------------------------------------

    def add_noise_rows(company: str, years: list[int]):
        cid = company_id_by_name[company]
        for metric_name in metrics:
            mid = metric_id_by_name[metric_name]
            for yr in years:
                # Skip the rows we have already inserted for Humana's key metric
                if (
                    cid == humana_id
                    and mid == w_avg_metric_id
                    and yr in {2005, 2006, 2007}
                ):
                    continue
                # Generate a pseudo-random but deterministic (seeded) value so
                # results are reproducible across runs.
                random.seed(f"{cid}-{mid}-{yr}")
                val = round(random.uniform(10.0, 150.0), 2)
                _exec(
                    cur,
                    "INSERT INTO company_metrics (company_id, metric_id, year, value) VALUES (?, ?, ?, ?)",
                    (cid, mid, yr, val),
                )

    add_noise_rows("Humana Inc.", list(range(2000, 2010)))
    add_noise_rows("OtherCo", list(range(2000, 2010)))
    add_noise_rows("Big Finance Corp", list(range(1995, 2010)))

    # Commit & close
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multiple companies and metrics."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
