import sqlite3
import argparse
import os
import random
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a noticeably richer SQLite database than the
minimal version produced in step-2.  The goal is to keep the information
necessary to answer the target question (average MST net-sales 2013-2015)
intact, while surrounding it with realistic but irrelevant data so that the
agent’s search space becomes larger.

Schema overview (all monetary values are stored in *millions* of USD):

1. divisions
   ┌────────────┬───────────┐
   │ id INTEGER │ name TEXT │
   └────────────┴───────────┘
   Primary-key table enumerating business segments.

2. financial_metrics
   ┌────────────┬───────────┬──────────────┬────────┐
   │ division_id│ year INT  │ metric_name  │ value  │
   └────────────┴───────────┴──────────────┴────────┘
   Stores assorted annual metrics (e.g. net_sales, operating_profit, backlog).
   For MST we will insert the authoritative net_sales figures for 2013-2015.

3. quarterly_sales
   ┌────────────┬────────┬────────┬────────┐
   │ division_id│ year   │ quarter│ value  │
   └────────────┴────────┴────────┴────────┘
   Breaks annual net_sales into quarters.  For MST the four quarters sum to
   the canonical annual numbers; for the other divisions random plausible
   data are generated.

4. mst_financials (legacy – identical to the non-augmented DB)
   ┌──────────┬────────────────────┐
   │ year INT │ net_sales_millions │
   └──────────┴────────────────────┘

Keeping the small legacy table means that *old* tools still function, while
new tools can exercise the more complex schema.
"""

# ---------------------------------------------------------------------------
# Deterministic seed for reproducibility
# ---------------------------------------------------------------------------
random.seed(42)

# Canonical MST net-sales data (the ground-truth numbers)
MST_NET_SALES: Dict[int, int] = {
    2013: 9037,
    2014: 8732,
    2015: 9091,
}

# Additional divisions we sprinkle in for distraction purposes
ADDITIONAL_DIVISIONS = {
    "Aeronautics": {2013: 14500, 2014: 15120, 2015: 15010},
    "Space":        {2013: 7000,  2014: 7200,  2015: 7600},
    "Missiles & FC":{2013: 6200,  2014: 6150,  2015: 6400},
}

# Simple helper to break an annual number into deterministic quarters that sum
# to the total while not being trivially equal.
_QUARTER_WEIGHTS = [0.24, 0.26, 0.25, 0.25]  # chosen to sum to 1.00

def _split_into_quarters(total: int) -> List[int]:
    q_values = [int(round(total * w)) for w in _QUARTER_WEIGHTS]
    diff = total - sum(q_values)
    # Fix rounding drift by adjusting the last quarter.
    q_values[-1] += diff
    return q_values


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create tables
    cur.executescript(
        """
        CREATE TABLE divisions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_metrics (
            division_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value       INTEGER NOT NULL,
            PRIMARY KEY (division_id, year, metric_name),
            FOREIGN KEY (division_id) REFERENCES divisions(id)
        );

        CREATE TABLE quarterly_sales (
            division_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            quarter     INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            value       INTEGER NOT NULL,
            PRIMARY KEY (division_id, year, quarter),
            FOREIGN KEY (division_id) REFERENCES divisions(id)
        );

        -- Legacy table preserved for backward compatibility
        CREATE TABLE mst_financials (
            year                INTEGER PRIMARY KEY,
            net_sales_millions  INTEGER NOT NULL
        );
        """
    )

    # 2. Insert divisions
    all_division_names = ["MST"] + list(ADDITIONAL_DIVISIONS.keys())
    division_id_map: Dict[str, int] = {}
    for name in all_division_names:
        cur.execute("INSERT INTO divisions(name) VALUES (?)", (name,))
        division_id_map[name] = cur.lastrowid

    # 3. Insert MST legacy rows
    for yr, sales in MST_NET_SALES.items():
        cur.execute(
            "INSERT INTO mst_financials(year, net_sales_millions) VALUES(?, ?)",
            (yr, sales),
        )

    # 4. Populate financial_metrics & quarterly_sales for all divisions
    def _insert_division_data(div_name: str, year_values: Dict[int, int]):
        d_id = division_id_map[div_name]
        for yr, total in year_values.items():
            # Annual metric
            cur.execute(
                """
                INSERT INTO financial_metrics(division_id, year, metric_name, value)
                VALUES(?, ?, 'net_sales', ?)
                """,
                (d_id, yr, total),
            )
            # Quarterly breakdown
            for q, val in enumerate(_split_into_quarters(total), start=1):
                cur.execute(
                    """
                    INSERT INTO quarterly_sales(division_id, year, quarter, value)
                    VALUES(?, ?, ?, ?)
                    """,
                    (d_id, yr, q, val),
                )

    # Insert MST first (ground truth), then noise divisions
    _insert_division_data("MST", MST_NET_SALES)
    for name, vals in ADDITIONAL_DIVISIONS.items():
        _insert_division_data(name, vals)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
