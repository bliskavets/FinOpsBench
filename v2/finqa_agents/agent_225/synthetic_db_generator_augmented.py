import argparse
import os
import sqlite3
from datetime import date


###############################################################################
# Synthetic DB *augmented* version
###############################################################################
# The goal is to complicate the database a little bit while still keeping the
# ground-truth information intact.  We split each logical "metric" into a
# separate entry in the `metrics` table and reference it from the
# `metric_values` table.  We also add a handful of completely irrelevant
# metrics/dates so that an agent can be distracted if it does not reason
# correctly.
###############################################################################


CORE_METRICS = {
    # -------------  metrics truly required to answer the question -------------
    "interest_gross": [
        ("2007-01-01", 50),  # millions USD
        ("2007-12-31", 53),
    ],
    "penalties_gross": [
        ("2007-01-01", 15),  # millions USD –> 50 + 15 = 65 (needed)
        ("2007-12-31", 16),
    ],
    "net_utb_effective_tax_rate": [
        ("2007-01-01", 261),
        ("2007-12-31", 334),  # denominator used for the 19.4 % answer
    ],
    # -------------------------------------------------------------------------
    # Everything below is *noise* and not required to compute the final answer.
    # It is here purely to enlarge the search space for an LLM-based agent.
    # -------------------------------------------------------------------------
    "gross_utb_balance": [
        ("2007-01-01", 691),
        ("2007-12-31", 680),
    ],
    "overhead_expense": [
        ("2006-12-31", 1234),
        ("2007-12-31", 1301),
    ],
    "marketing_spend": [
        ("2007-03-31", 200),
        ("2007-06-30", 250),
        ("2007-09-30", 275),
    ],
}


###############################################################################
# Helper – (re)create an SQLite DB file with the schema & mock data
###############################################################################

def create_augmented_database(db_path: str):
    """Create an SQLite database populated with both the core and the noisy
    metrics.  The file is overwritten if it already exists.
    """

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Two-table star-ish schema
    cur.executescript(
        """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE metric_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            metric_date TEXT NOT NULL,             -- ISO yyyy-mm-dd
            value REAL NOT NULL,                   -- stored in millions USD
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # Insert the metrics themselves first in deterministic order (sorted by key)
    for metric_name in sorted(CORE_METRICS.keys()):
        cur.execute("INSERT INTO metrics (name) VALUES (?);", (metric_name,))
        metric_id = cur.lastrowid

        # Now populate the metric_values table
        for metric_date, val in CORE_METRICS[metric_name]:
            cur.execute(
                """
                INSERT INTO metric_values (metric_id, metric_date, value)
                VALUES (?, ?, ?);
                """,
                (metric_id, metric_date, val),
            )

    conn.commit()
    conn.close()


###############################################################################
# Entry-point – this file is intended to run as a script the same way the
# original generator does.
###############################################################################


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator – UTB scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the generated SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
