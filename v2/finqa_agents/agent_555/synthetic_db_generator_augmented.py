import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Synthetic Augmented Finance Database Generator
=============================================
This script creates a richer SQLite database than the minimal one used in the
basic environment.  It deliberately scatters the four *crucial* percentage
figures that have to be combined to obtain the final answer (73 %) across a
normalised schema and mixes them with additional, irrelevant data points.  The
result is an environment that requires several hops (JOIN + aggregation) to
reach the numbers of interest, making life harder for a naïve agent.

Schema Overview
---------------
1. metrics
   • id            – INTEGER PRIMARY KEY
   • name          – TEXT UNIQUE (e.g. "unit_shipments_change")

2. metric_components
   • id            – INTEGER PRIMARY KEY
   • metric_id     – INTEGER  →  metrics(id)
   • component     – TEXT      (semantic label, e.g. "core", "delta")
   • value_int     – INTEGER   (individual contribution in %-points)

A *metric’s* percentage is the **sum** of its component values.  Splitting the
figures forces the agent to aggregate.

The four target metrics and their component breakdowns are:
• unit_shipments_change            → 20 + 7 = 27
• home_business_sales_change       →  9 + 7 = 16
• worldwide_handset_market_change  → 10 + 6 = 16
• segment_market_share             → 10 + 4 = 14

To increase distraction, extra metrics with realistic-sounding names are also
inserted.  They do *not* participate in the correct answer.
"""

def _ensure_dir(path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_components (
            id         INTEGER PRIMARY KEY,
            metric_id  INTEGER NOT NULL,
            component  TEXT    NOT NULL,
            value_int  INTEGER NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        )
        """
    )


def _insert_metric(cur: sqlite3.Cursor, name: str, components: List[Tuple[str, int]]):
    """Insert *name* into metrics and its *components* into metric_components."""
    cur.execute("INSERT INTO metrics(name) VALUES (?)", (name,))
    metric_id = cur.lastrowid

    cur.executemany(
        "INSERT INTO metric_components(metric_id, component, value_int) VALUES (?, ?, ?)",
        [(metric_id, c_name, c_val) for c_name, c_val in components],
    )


def _populate_data(cur: sqlite3.Cursor):
    # Clear previous contents if the generator is re-run.
    cur.execute("DELETE FROM metric_components")
    cur.execute("DELETE FROM metrics")

    # --- Metrics relevant to the ground-truth answer (73 %) ---
    _insert_metric(cur, "unit_shipments_change", [("core", 20), ("delta", 7)])
    _insert_metric(cur, "home_business_sales_change", [("organic", 9), ("synergy", 7)])
    _insert_metric(cur, "worldwide_handset_market_change", [("baseline", 10), ("growth", 6)])
    _insert_metric(cur, "segment_market_share", [("estimation", 10), ("rounding", 4)])

    # --- Additional distracting metrics ---
    _insert_metric(cur, "asp_decrease", [("mix_effect", -5), ("pricing", -4)])
    _insert_metric(cur, "marketing_expenses_change", [("campaign", 3), ("digital", 2)])
    _insert_metric(cur, "r_and_d_spend", [("innovation", 6), ("compliance", 1)])


def generate_augmented_db(db_path: str = "synthetic_finance.db") -> None:
    """Create / overwrite *db_path* with the augmented finance schema."""
    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
