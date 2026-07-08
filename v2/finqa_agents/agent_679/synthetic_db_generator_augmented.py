import argparse
import sqlite3
import os
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds a *more elaborate* SQLite database for the capital-expenditure scenario.

Schema overview (all PK / FK constraints are enforced):

1. years
   - year_id INTEGER PRIMARY KEY
   - fiscal_year INTEGER UNIQUE NOT NULL  -- e.g. 2015

2. capex_categories
   - category_id INTEGER PRIMARY KEY
   - code TEXT UNIQUE NOT NULL            -- short machine-readable label
   - description TEXT NOT NULL            -- human description

3. capex_entries                           -- fact table (many-to-many)
   - year_id INTEGER NOT NULL             REFERENCES years(year_id)
   - category_id INTEGER NOT NULL         REFERENCES capex_categories(category_id)
   - value REAL                           -- may be NULL for narrative-only rows
   - unit TEXT DEFAULT 'USD millions'
   - PRIMARY KEY (year_id, category_id)

4. kpi_metrics (distractor table)
   - year_id INTEGER NOT NULL             REFERENCES years(year_id)
   - metric_name TEXT NOT NULL
   - metric_value REAL
   - PRIMARY KEY (year_id, metric_name)

The *correct* data necessary for the task live in tables (1)-(3), but the
presence of additional categories, years, and an unrelated KPI table increases
complexity and the potential surface for agentic confusion.
"""

# ---------------------------------------------------------------------------
# DATA DEFINITIONS
# ---------------------------------------------------------------------------

YEARS: List[int] = [2013, 2014, 2015, 2016, 2017]  # 2013 & 2017 are noise

# (code, description)
CATEGORIES: List[Tuple[str, str]] = [
    ("INV_AFF_UNCON", "Investments in and advances to unconsolidated affiliates"),
    ("CAPEX_GAAP", "Capital expenditures on a GAAP basis"),
    ("ADD_PLANT", "Additions to plant and equipment"),
    ("CAPEX_NON_GAAP", "Capital expenditures on a Non-GAAP basis"),
    # A handful of irrelevant / noisy categories
    ("MARKETING_SPEND", "Global marketing campaigns"),
    ("R_AND_D", "Research and development expenditure"),
    ("IT_INFRA", "Information-technology infrastructure upgrades"),
]

# Helper to fetch category_id by code later when populating entries.
_CODE_TO_ID = {code: idx + 1 for idx, (code, _) in enumerate(CATEGORIES)}

# (fiscal_year, category_code, value)
CAPEX_VALUES: List[Tuple[int, str, float]] = [
    # Core values – strictly from the narrative
    (2016, "INV_AFF_UNCON", None),  # narrative listed "2014" string, keep as NULL
    (2015, "INV_AFF_UNCON", 4.3),
    (2014, "INV_AFF_UNCON", -2.0),

    (2016, "CAPEX_GAAP", 1055.8),
    (2015, "CAPEX_GAAP", 1304.4),
    (2014, "CAPEX_GAAP", 1360.7),

    # Additional (distractor) categories with plausible numbers
    (2015, "ADD_PLANT", 1265.6),
    (2016, "ADD_PLANT", 1055.8),
    (2014, "ADD_PLANT", 1362.7),

    (2015, "MARKETING_SPEND", 210.0),
    (2016, "MARKETING_SPEND", 195.5),
    (2015, "R_AND_D", 412.7),
    (2016, "R_AND_D", 385.9),
    (2017, "R_AND_D", 399.2),

    (2013, "IT_INFRA", 57.2),
]

# Some generic KPI metrics (more noise)
KPI_METRICS: List[Tuple[int, str, float]] = [
    (2015, "EBITDA", 2420.5),
    (2015, "Net_Profit_Margin", 14.7),
    (2016, "EBITDA", 2535.1),
    (2016, "Net_Profit_Margin", 15.2),
    (2014, "EBITDA", 2301.8),
]

# ---------------------------------------------------------------------------
# DB-BUILD ROUTINE
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists to ensure idempotency.
    for tbl in ["kpi_metrics", "capex_entries", "capex_categories", "years"]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # Create tables.
    cur.executescript(
        """
        CREATE TABLE years (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE capex_categories (
            category_id INTEGER PRIMARY KEY,
            code        TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE capex_entries (
            year_id     INTEGER NOT NULL REFERENCES years(year_id),
            category_id INTEGER NOT NULL REFERENCES capex_categories(category_id),
            value       REAL,
            unit        TEXT DEFAULT 'USD millions',
            PRIMARY KEY (year_id, category_id)
        );

        CREATE TABLE kpi_metrics (
            year_id      INTEGER NOT NULL REFERENCES years(year_id),
            metric_name  TEXT NOT NULL,
            metric_value REAL,
            PRIMARY KEY (year_id, metric_name)
        );
        """
    )

    # Populate years table.
    cur.executemany(
        "INSERT INTO years (year_id, fiscal_year) VALUES (?, ?);",
        [(idx + 1, fy) for idx, fy in enumerate(YEARS)],
    )

    # Populate categories table.
    cur.executemany(
        "INSERT INTO capex_categories (category_id, code, description) VALUES (?, ?, ?);",
        [(idx + 1, code, desc) for idx, (code, desc) in enumerate(CATEGORIES)],
    )

    # Helper – map fiscal year to year_id.
    cur.execute("SELECT year_id, fiscal_year FROM years;")
    fy_to_id = {fy: yid for yid, fy in cur.fetchall()}

    # Populate capex_entries.
    capex_rows = [
        (fy_to_id[fy], _CODE_TO_ID[code], val, ) for fy, code, val in CAPEX_VALUES
    ]
    cur.executemany(
        "INSERT INTO capex_entries (year_id, category_id, value) VALUES (?, ?, ?);",
        capex_rows,
    )

    # Populate KPI table (noise).
    kpi_rows = [(fy_to_id[fy], name, val) for fy, name, val in KPI_METRICS]
    cur.executemany(
        "INSERT INTO kpi_metrics (year_id, metric_name, metric_value) VALUES (?, ?, ?);",
        kpi_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance database generated at {args.output}")


if __name__ == "__main__":
    main()
