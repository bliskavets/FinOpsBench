import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* SQLite database than the minimal one built in
`synthetic_db_generator.py`.  The goal is to increase the amount of
irrelevant-but-plausible information so that an autonomous agent has to take a
longer reasoning path to locate the data required for the task.

Schema (high-level view)
------------------------
companies(
    id          INTEGER PK,
    name        TEXT UNIQUE NOT NULL
)

metric_categories(
    id          INTEGER PK,
    name        TEXT UNIQUE NOT NULL
)

metrics(
    id              INTEGER PK,
    company_id      INTEGER NOT NULL REFERENCES companies(id),
    category_id     INTEGER NOT NULL REFERENCES metric_categories(id),
    name            TEXT NOT NULL,                -- e.g. "proceeds_from_sales_of_property_and_equipment"
    unit            TEXT NOT NULL DEFAULT 'USD',
    UNIQUE(company_id, name)
)

metric_year_values(
    metric_id   INTEGER NOT NULL REFERENCES metrics(id),
    year        INTEGER NOT NULL,
    value       REAL    NOT NULL,
    PRIMARY KEY(metric_id, year)
)

Extra noise tables are also introduced to tempt the agent into dead ends.  None
of those tables is necessary for the final answer but they add to the cognitive
load.
"""

def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies(
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metric_categories(
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics(
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            name        TEXT NOT NULL,
            unit        TEXT NOT NULL DEFAULT 'USD',
            UNIQUE(company_id, name),
            FOREIGN KEY(company_id)  REFERENCES companies(id),
            FOREIGN KEY(category_id) REFERENCES metric_categories(id)
        );

        CREATE TABLE IF NOT EXISTS metric_year_values(
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY(metric_id, year),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );

        /* Distraction / noise tables */
        CREATE TABLE IF NOT EXISTS executive_compensation(
            exec_id INTEGER,
            year    INTEGER,
            cash    REAL,
            stock   REAL
        );
        """
    )


def _insert_one(cur: sqlite3.Cursor, table: str, **kwargs) -> int:
    cols = ", ".join(kwargs.keys())
    placeholders = ", ".join(["?"] * len(kwargs))
    sql = f"INSERT OR IGNORE INTO {table}({cols}) VALUES({placeholders})"
    cur.execute(sql, tuple(kwargs.values()))
    # fetch id – works because name is UNIQUE for the relevant tables
    key_col = "name" if "name" in kwargs else list(kwargs.keys())[0]
    cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?", (kwargs[key_col],))
    return cur.fetchone()[0]


def populate_core_entities(cur: sqlite3.Cursor):
    # Companies
    companies = [
        "WasteServices",   # the target company
        "TrashCorp",
        "EcoWaste",
    ]
    company_ids = {name: _insert_one(cur, "companies", name=name) for name in companies}

    # Metric categories
    categories = [
        "cash_flow",
        "capex",
        "revenue",
        "insurance",
    ]
    category_ids = {name: _insert_one(cur, "metric_categories", name=name) for name in categories}

    # Metrics for each company (target + decoys)
    metrics_to_insert = [
        # Target metric
        ("WasteServices", "cash_flow", "proceeds_from_sales_of_property_and_equipment"),

        # Additional genuine but irrelevant metrics for WasteServices
        ("WasteServices", "cash_flow", "cash_provided_by_operating_activities"),
        ("WasteServices", "capex",     "purchases_of_property_and_equipment"),
        ("WasteServices", "revenue",   "total_revenue"),
        ("WasteServices", "insurance", "financial_assurance_obligations"),

        # Metrics for other companies (noise)
        ("TrashCorp",     "cash_flow", "proceeds_from_sales_of_property_and_equipment"),
        ("EcoWaste",      "cash_flow", "proceeds_from_sales_of_property_and_equipment"),
    ]

    metric_ids = {}
    for company, category, metric_name in metrics_to_insert:
        cid = company_ids[company]
        catid = category_ids[category]
        mid = _insert_one(
            cur,
            "metrics",
            company_id=cid,
            category_id=catid,
            name=metric_name,
        )
        metric_ids[(company, metric_name)] = mid

    # Insert yearly values ----------------------------------------------------
    def random_usd(low: float, high: float) -> float:
        return round(random.uniform(low, high), 1)

    # Target metric values (ground-truth for 2015-2017)
    target_values = {2015: 21.2, 2016: 9.8, 2017: 6.1, 2014: 18.4, 2018: 7.2}
    for yr, val in target_values.items():
        cur.execute(
            "INSERT OR REPLACE INTO metric_year_values(metric_id, year, value) VALUES(?, ?, ?)",
            (metric_ids[("WasteServices", "proceeds_from_sales_of_property_and_equipment")], yr, val),
        )

    # Irrelevant metrics for WasteServices (random values 2014-2019)
    other_metrics_ws = [
        "cash_provided_by_operating_activities",
        "purchases_of_property_and_equipment",
        "total_revenue",
        "financial_assurance_obligations",
    ]
    for metric in other_metrics_ws:
        for yr in range(2014, 2020):
            val = random_usd(500, 3000)
            cur.execute(
                "INSERT OR REPLACE INTO metric_year_values(metric_id, year, value) VALUES(?, ?, ?)",
                (metric_ids[("WasteServices", metric)], yr, val),
            )

    # Insert values for other companies (noise) ------------------------------
    for company in ("TrashCorp", "EcoWaste"):
        for yr in range(2014, 2020):
            val = random_usd(5, 30)
            cur.execute(
                "INSERT OR REPLACE INTO metric_year_values(metric_id, year, value) VALUES(?, ?, ?)",
                (metric_ids[(company, "proceeds_from_sales_of_property_and_equipment")], yr, val),
            )

    # Populate executive_compensation (pure distraction) ---------------------
    for exec_id in range(1, 6):
        for yr in range(2014, 2020):
            cash = random_usd(0.3, 3.0)  # millions
            stock = random_usd(0.1, 5.0)  # millions
            cur.execute(
                "INSERT OR REPLACE INTO executive_compensation(exec_id, year, cash, stock) VALUES(?, ?, ?, ?)",
                (exec_id, yr, cash, stock),
            )


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path for the SQLite database to create/overwrite",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    populate_core_entities(cur)

    conn.commit()
    conn.close()

    print(f"[INFO] Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
