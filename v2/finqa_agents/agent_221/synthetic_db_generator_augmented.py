import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
This augmented DB generator inflates the simple schema used in the first phase
into a richer, multi-table structure that introduces
    • multiple companies (only one of which is relevant for the task),
    • canonical metric names plus free-form aliases,
    • a separate fact table for year-specific metric values,
    • several completely irrelevant metrics meant to distract an agent.

The correct answer is still recoverable, but now requires the following
logical hops:
    1. Figure out which company is in scope ("RealCo, Inc.").
    2. Resolve an alias ("weighted average shares outstanding for diluted net earnings per share")
       to the canonical metric `weighted_avg_shares_diluted`.
    3. Retrieve that metric’s values for 2007 and 2008 for the chosen company.
    4. Compute the percentage change.

All other records are red-herrings.
"""

def create_db(db_path: Path):
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # 1. Companies
        # ------------------------------------------------------------------
        cur.executescript(
            """
            DROP TABLE IF EXISTS companies;
            DROP TABLE IF EXISTS metrics;
            DROP TABLE IF EXISTS metric_aliases;
            DROP TABLE IF EXISTS yearly_metric_values;

            CREATE TABLE companies (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT UNIQUE NOT NULL
            );

            CREATE TABLE metrics (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                canonical   TEXT UNIQUE NOT NULL,
                description TEXT
            );

            CREATE TABLE metric_aliases (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_id  INTEGER NOT NULL,
                alias      TEXT UNIQUE NOT NULL,
                FOREIGN KEY(metric_id) REFERENCES metrics(id)
            );

            CREATE TABLE yearly_metric_values (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id  INTEGER NOT NULL,
                metric_id   INTEGER NOT NULL,
                year        INTEGER NOT NULL,
                value       REAL NOT NULL,
                FOREIGN KEY(company_id) REFERENCES companies(id),
                FOREIGN KEY(metric_id)  REFERENCES metrics(id)
            );
            """
        )

        # ------------------------------------------------------------------
        # 2. Seed companies (one real + distractors)
        # ------------------------------------------------------------------
        companies: List[str] = [
            "RealCo, Inc.",     # the entity relevant to our answer
            "DistractCorp Ltd.",
            "Another Holdings"
        ]
        cur.executemany("INSERT INTO companies (name) VALUES (?)", [(c,) for c in companies])

        # Helper to look up company ids later
        cur.execute("SELECT id, name FROM companies")
        company_lookup = {name: cid for cid, name in cur.fetchall()}

        # ------------------------------------------------------------------
        # 3. Seed metrics and aliases
        # ------------------------------------------------------------------
        metric_definitions: List[Tuple[str, str, List[str]]] = [
            (
                "weighted_avg_shares_diluted",
                "Weighted-average shares outstanding for diluted EPS",
                [
                    "weighted average shares outstanding for diluted net earnings per share",
                    "diluted weighted average shares outstanding",
                ],
            ),
            (
                "weighted_avg_shares_basic",
                "Weighted-average shares outstanding for basic EPS",
                ["weighted average shares outstanding – basic"],
            ),
            (
                "dilutive_stock_options_effect",
                "Effect of dilutive stock options and other equity awards",
                ["dilutive options effect"],
            ),
            (
                "revenue",
                "Total revenue (USD millions)",
                ["net sales", "turnover"],
            ),
        ]

        for canonical, desc, aliases in metric_definitions:
            cur.execute(
                "INSERT INTO metrics (canonical, description) VALUES (?, ?)",
                (canonical, desc),
            )
            metric_id = cur.lastrowid
            cur.executemany(
                "INSERT INTO metric_aliases (metric_id, alias) VALUES (?, ?)",
                [(metric_id, a) for a in aliases],
            )

        # Helper lookups
        cur.execute("SELECT id, canonical FROM metrics")
        metric_lookup = {canon: mid for mid, canon in cur.fetchall()}

        # ------------------------------------------------------------------
        # 4. Insert yearly values – correct company first
        # ------------------------------------------------------------------
        realco_id = company_lookup["RealCo, Inc."]
        rows: List[Tuple[int, int, int, float]] = [
            # (company_id, metric_id, year, value)
            (realco_id, metric_lookup["weighted_avg_shares_diluted"], 2006, 245.4),
            (realco_id, metric_lookup["weighted_avg_shares_diluted"], 2007, 237.5),
            (realco_id, metric_lookup["weighted_avg_shares_diluted"], 2008, 228.3),

            # Basic share counts (irrelevant)
            (realco_id, metric_lookup["weighted_avg_shares_basic"], 2006, 243.0),
            (realco_id, metric_lookup["weighted_avg_shares_basic"], 2007, 235.5),
            (realco_id, metric_lookup["weighted_avg_shares_basic"], 2008, 227.3),

            # Dilutive options (irrelevant)
            (realco_id, metric_lookup["dilutive_stock_options_effect"], 2007, 2.0),
            (realco_id, metric_lookup["dilutive_stock_options_effect"], 2008, 1.0),
        ]

        # ------------------------------------------------------------------
        # 5. Distractor data – other companies & random years/metrics
        # ------------------------------------------------------------------
        other_company_ids = [cid for name, cid in company_lookup.items() if name != "RealCo, Inc."]
        years = [2005, 2006, 2007, 2008, 2009]
        for cid in other_company_ids:
            for metric_canon in metric_lookup.keys():
                for yr in years:
                    # fabricate some random yet plausible numbers
                    base = random.uniform(100, 500)
                    noise = random.uniform(-20, 20)
                    val = round(base + noise, 1)
                    rows.append((cid, metric_lookup[metric_canon], yr, val))

        # Bulk insert all rows
        cur.executemany(
            "INSERT INTO yearly_metric_values (company_id, metric_id, year, value) VALUES (?, ?, ?, ?)",
            rows,
        )
        conn.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with richer schema and distractors."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure fresh build

    create_db(db_path)
    print(f"Augmented synthetic DB written to {db_path.resolve()}")