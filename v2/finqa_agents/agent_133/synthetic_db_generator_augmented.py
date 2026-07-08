import argparse
import sqlite3
import os
import random
from typing import List, Tuple

"""
This augmented DB generator makes the retrieval path longer and noisier
than in the minimal version.  
We introduce the following schema:

1. subsidiaries
   id          INTEGER  PK
   name        TEXT
   category    TEXT            -- e.g. "property_and_casualty", "us_life", etc.

2. financial_metrics
   id              INTEGER  PK
   subsidiary_id   INTEGER           REFERENCES subsidiaries(id)
   metric          TEXT              -- e.g. "statutory_surplus", "net_income"
   year            INTEGER
   value           REAL              -- value in USD millions (for statutory_surplus)

Only a **subset** of the rows are necessary to answer the question, but we
populate the DB with many irrelevant rows to increase complexity.

The statutory‐surplus rows that DO matter are split across *two* subsidiaries
belonging to the ``property_and_casualty`` category.  Their values add up to
7 412 and 7 645 for 2011 and 2012, respectively, so that the same 3.1 % growth
rate can still be recovered, only after an extra aggregation hop.
"""

def make_connection(path: str) -> sqlite3.Connection:
    if os.path.exists(path):
        os.remove(path)
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# Helper functions for fake / noisy data generation
# ---------------------------------------------------------------------------

def random_other_metric_value() -> float:
    """Return a random float in a broad range used for noisy rows."""
    return round(random.uniform(100, 20_000), 2)


def generate_noise_rows(sub_ids: List[int], years: List[int], metrics: List[str]) -> List[Tuple[int, str, int, float]]:
    rows = []
    for sub_id in sub_ids:
        for year in years:
            for metric in metrics:
                rows.append((sub_id, metric, year, random_other_metric_value()))
    return rows

# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def create_database(path: str = "synthetic_finance.db"):
    conn = make_connection(path)
    cur = conn.cursor()

    # ----------------- Create schema -----------------
    cur.execute(
        """
        CREATE TABLE subsidiaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        )
        """
    )

    # ----------------- Insert subsidiaries -----------------
    subsidiaries = [
        ("Property & Casualty – East", "property_and_casualty"),   # id 1
        ("Property & Casualty – West", "property_and_casualty"),   # id 2
        ("US Life Insurance", "us_life"),                        # id 3
        ("International Life", "int_life"),                      # id 4
        ("Asset Management", "asset_mgmt"),                      # id 5 (noise)
        ("Japan Ops", "foreign_ops"),                             # id 6 (noise)
    ]
    cur.executemany("INSERT INTO subsidiaries (name, category) VALUES (?, ?)", subsidiaries)

    # Fetch generated IDs (AUTOINCREMENT ensures order, but be explicit)
    cur.execute("SELECT id, name FROM subsidiaries")
    id_lookup = {name: _id for _id, name in cur.fetchall()}

    # ----------------- Insert statutory_surplus rows (the *relevant* ones) -----------------
    # Values chosen so that their **sum** matches the numbers from the narrative/table.
    statutory_rows = [
        # 2011 split -> 4 800 + 2 612 = 7 412
        (id_lookup["Property & Casualty – East"],  "statutory_surplus", 2011, 4800.0),
        (id_lookup["Property & Casualty – West"],  "statutory_surplus", 2011, 2612.0),
        # 2012 split -> 5 000 + 2 645 = 7 645
        (id_lookup["Property & Casualty – East"],  "statutory_surplus", 2012, 5000.0),
        (id_lookup["Property & Casualty – West"],  "statutory_surplus", 2012, 2645.0),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (subsidiary_id, metric, year, value) VALUES (?, ?, ?, ?)",
        statutory_rows,
    )

    # ----------------- Insert *noise* rows -----------------
    noise_metrics = ["net_income", "premiums_written", "assets_under_management"]
    years_noise = [2010, 2011, 2012, 2013]
    noise_rows = generate_noise_rows(list(id_lookup.values()), years_noise, noise_metrics)

    cur.executemany(
        "INSERT INTO financial_metrics (subsidiary_id, metric, year, value) VALUES (?, ?, ?, ?)",
        noise_rows,
    )

    conn.commit()
    conn.close()
    print(f"Augmented synthetic DB written to {path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create")
    args = parser.parse_args()

    create_database(args.output)