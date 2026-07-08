import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator creates a significantly more elaborate Sqlite
schema than the minimal version.

Goal of the augmentation:
1. Increase the number of tables and relationships so that an agent must
   traverse multiple hops (years → assumption id → value) to obtain the
   data that matter.
2. Seed the database with a fair amount of *distractor* data that are not
   relevant to the target question but look plausible enough to tempt a
   careless agent (e.g. other years, other assumptions, macro-economic
   indicators, etc.).
3. Keep the original facts intact:                     
      expected_volatility (2012) = 27.8 %              
      expected_volatility (2013) = 28.9 %

Schema (v2 – augmented):
    fiscal_years (id INTEGER PK, fiscal_year INTEGER UNIQUE)
    assumption_categories (id INTEGER PK, category_name TEXT)
    assumptions (
        id INTEGER PK,
        assumption_name TEXT,
        category_id INTEGER,
        FOREIGN KEY (category_id) REFERENCES assumption_categories(id)
    )
    assumption_values (
        year_id INTEGER,
        assumption_id INTEGER,
        value REAL,
        PRIMARY KEY (year_id, assumption_id),
        FOREIGN KEY (year_id)     REFERENCES fiscal_years(id),
        FOREIGN KEY (assumption_id) REFERENCES assumptions(id)
    )

    # Irrelevant / distraction tables
    macro_indicators (...)
    employee_groups   (...)

The target information is two rows inside `assumption_values`, but an agent
won’t know which ones unless it reasons through the joins.
"""

###############################################################################
# Synthetic data to be inserted
###############################################################################

def build_static_reference_data(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Populate dimension tables and return handy ID look-ups."""
    # 1. fiscal_years
    fiscal_years = [2010, 2011, 2012, 2013, 2014, 2015]
    cur.executemany(
        "INSERT INTO fiscal_years (fiscal_year) VALUES (?)",
        [(y,) for y in fiscal_years],
    )
    cur.execute("SELECT id, fiscal_year FROM fiscal_years")
    year_id_by_year = {row[1]: row[0] for row in cur.fetchall()}

    # 2. assumption_categories
    categories = [
        ("option_pricing",),
        ("macro",),
        ("compensation",),
    ]
    cur.executemany(
        "INSERT INTO assumption_categories (category_name) VALUES (?)", categories
    )
    cur.execute("SELECT id, category_name FROM assumption_categories")
    cat_id_by_name = {row[1]: row[0] for row in cur.fetchall()}

    # 3. assumptions
    assumptions: List[Tuple[str, str]] = [
        ("expected_volatility", "option_pricing"),
        ("risk_free_rate", "option_pricing"),
        ("dividend_yield", "option_pricing"),
        ("inflation_rate", "macro"),
        ("unemployment_rate", "macro"),
        ("salary_growth", "compensation"),
    ]

    cur.executemany(
        "INSERT INTO assumptions (assumption_name, category_id) VALUES (?, ?)",
        [(name, cat_id_by_name[cat]) for name, cat in assumptions],
    )
    cur.execute("SELECT id, assumption_name FROM assumptions")
    assump_id_by_name = {row[1]: row[0] for row in cur.fetchall()}

    return {
        "year_id": year_id_by_year,
        "assumption_id": assump_id_by_name,
    }


def seed_assumption_values(cur: sqlite3.Cursor, ids: Dict[str, Dict]):
    """Insert both the *relevant* and plenty of *irrelevant* assumption values."""
    year_id = ids["year_id"]
    aid = ids["assumption_id"]

    # Core facts (needed for the answer)
    core_rows = [
        (year_id[2012], aid["expected_volatility"], 27.8),
        (year_id[2013], aid["expected_volatility"], 28.9),
    ]

    # Other option-pricing assumptions (distractors)
    distractor_option_rows = [
        (year_id[2012], aid["risk_free_rate"], 0.8),
        (year_id[2013], aid["risk_free_rate"], 0.7),
        (year_id[2012], aid["dividend_yield"], 3.2),
        (year_id[2013], aid["dividend_yield"], 3.2),
        # Surrounding years – identical schema but irrelevant for the question
        (year_id[2010], aid["expected_volatility"], 29.1),
        (year_id[2011], aid["expected_volatility"], 28.3),
        (year_id[2014], aid["expected_volatility"], 27.5),
        (year_id[2015], aid["expected_volatility"], 26.9),
    ]

    # Macro-economic indicators (entirely irrelevant)
    macro_rows = [
        (year_id[2012], aid["inflation_rate"], 2.1),
        (year_id[2013], aid["inflation_rate"], 1.9),
        (year_id[2012], aid["unemployment_rate"], 7.4),
        (year_id[2013], aid["unemployment_rate"], 6.7),
    ]

    # Compensation metrics (irrelevant)
    comp_rows = [
        (year_id[2012], aid["salary_growth"], 3.0),
        (year_id[2013], aid["salary_growth"], 2.8),
    ]

    all_rows = core_rows + distractor_option_rows + macro_rows + comp_rows

    cur.executemany(
        "INSERT INTO assumption_values (year_id, assumption_id, value) VALUES (?, ?, ?)",
        all_rows,
    )


def create_irrelevant_tables(cur: sqlite3.Cursor):
    """Add a couple of completely unrelated tables to further mislead agents."""
    cur.execute(
        """
        CREATE TABLE employee_groups (
            id INTEGER PRIMARY KEY,
            group_name TEXT,
            average_tenure INTEGER
        )
        """
    )

    cur.executemany(
        "INSERT INTO employee_groups (group_name, average_tenure) VALUES (?, ?)",
        [
            ("Executive", 12),
            ("Management", 8),
            ("Staff", 5),
        ],
    )

    cur.execute(
        """
        CREATE TABLE macro_indicators (
            id INTEGER PRIMARY KEY,
            indicator_name TEXT,
            year INTEGER,
            value REAL
        )
        """
    )
    # Add a few dummy macro indicators
    cur.executemany(
        "INSERT INTO macro_indicators (indicator_name, year, value) VALUES (?, ?, ?)",
        [
            ("GDP_Growth", 2012, 2.2),
            ("GDP_Growth", 2013, 1.8),
            ("CPI", 2012, 230.280),
            ("CPI", 2013, 233.546),
        ],
    )


def generate_database(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Core dimension tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE assumption_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE assumptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assumption_name TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES assumption_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE assumption_values (
            year_id INTEGER NOT NULL,
            assumption_id INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year_id, assumption_id),
            FOREIGN KEY (year_id)      REFERENCES fiscal_years(id),
            FOREIGN KEY (assumption_id) REFERENCES assumptions(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Irrelevant but realistic tables
    # ------------------------------------------------------------------
    create_irrelevant_tables(cur)

    # ------------------------------------------------------------------
    # 3. Populate the dimension tables and retrieve generated IDs
    # ------------------------------------------------------------------
    ids = build_static_reference_data(cur)

    # ------------------------------------------------------------------
    # 4. Insert the assumption values (both core & distractors)
    # ------------------------------------------------------------------
    seed_assumption_values(cur, ids)

    # ------------------------------------------------------------------
    # 5. All done
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database will be written.",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
