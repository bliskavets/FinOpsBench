import argparse
import sqlite3
import os
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script produces an AUGMENTED version of the synthetic SQLite database that
is more complex than the minimal one created in `synthetic_db_generator.py`.

Design goals of the augmented DB:
1.  Break the one-table shortcut by splitting the information across multiple
    relational tables (`years`, `tax_components`).
2.  Populate additional, irrelevant years (2014, 2018) and many extra component
    records so that an agent has to filter correctly rather than grabbing the
    first result it sees.
3.  Keep the *true* numbers needed for the question so that they are still
    retrievable (in more hops) via proper joins and WHERE clauses.

Schema
======
1. years
   • id              INTEGER PRIMARY KEY
   • fiscal_year     INTEGER UNIQUE            -- e.g. 2017
   • notes           TEXT                      -- free-form, decoy text

2. tax_components
   • id              INTEGER PRIMARY KEY
   • year_id         INTEGER                   -- FK → years.id
   • component_type  TEXT                      -- e.g. "balance_end_of_year"
   • amount_mil      REAL                      -- value in millions
   FOREIGN KEY(year_id) REFERENCES years(id)
   (year_id, component_type) is UNIQUE.

Only one component_type is directly required for the current question
("balance_end_of_year"), but many other realistic rows are inserted to raise
noise level.
"""

def build_database(db_path: str):
    # Ensure directory exists so sqlite can create the file
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables for reproducibility
    cur.executescript(
        """
        DROP TABLE IF EXISTS tax_components;
        DROP TABLE IF EXISTS years;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL,
            notes TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            component_type TEXT NOT NULL,
            amount_mil REAL,
            UNIQUE(year_id, component_type),
            FOREIGN KEY(year_id) REFERENCES years(id)
        )
        """
    )

    # Helper to insert year and return its surrogate id
    def insert_year(year: int, notes: str = "") -> int:
        cur.execute("INSERT INTO years (fiscal_year, notes) VALUES (?, ?)", (year, notes))
        return cur.lastrowid

    # Helper to batch-insert components for a given fiscal year
    def insert_components(year_id: int, components: List[Tuple[str, float]]):
        cur.executemany(
            "INSERT OR REPLACE INTO tax_components (year_id, component_type, amount_mil) VALUES (?,?,?)",
            [(year_id, comp_type, amount) for comp_type, amount in components],
        )

    # -----------------------------
    # Insert the core fiscal years
    # -----------------------------
    data_by_year = {
        2015: {
            "balance_begin": 78.7,
            "additions_current_year": 5.8,
            "additions_prior_years": 0.9,
            "reductions_prior_years": -8.8,
            "reductions_statute_limit": -1.6,
            "settlements": -4.2,
            "acquisitions_assumed": 8.0,
            "fx_translation": -4.2,
            "balance_end_of_year": 74.6,
        },
        2016: {
            "balance_begin": 74.6,
            "additions_current_year": 8.8,
            "additions_prior_years": 2.1,
            "reductions_prior_years": -1.0,
            "reductions_statute_limit": -5.5,
            "settlements": -2.0,
            "acquisitions_assumed": 0.0,
            "fx_translation": -1.1,
            "balance_end_of_year": 75.9,
        },
        2017: {
            "balance_begin": 75.9,
            "additions_current_year": 3.2,
            "additions_prior_years": 0.0,
            "reductions_prior_years": -4.9,
            "reductions_statute_limit": -14.0,
            "settlements": -10.8,
            "acquisitions_assumed": 10.0,
            "fx_translation": 2.1,
            "balance_end_of_year": 61.5,
        },
        # Decoy years (noise)
        2014: {
            "balance_begin": 80.1,
            "balance_end_of_year": 78.7,
            "misc_adjustment": 0.2,
        },
        2018: {
            "balance_begin": 61.5,
            "balance_end_of_year": 59.4,
            "additions_current_year": 4.0,
        },
    }

    for fiscal_year, comp_dict in data_by_year.items():
        year_id = insert_year(fiscal_year, notes=f"Synthetic data for FY{fiscal_year}")
        components_to_insert = [(ctype, amt) for ctype, amt in comp_dict.items()]
        insert_components(year_id, components_to_insert)

    # Add several irrelevant component rows to increase complexity
    extra_noise_rows = [
        # year 2016 extra noise
        (2016, "non_deductible_expense_reversal", 1.3),
        (2017, "penalty_accrual", 0.7),
        (2015, "goodwill_adjustment", -0.5),
    ]
    for fy, ctype, amt in extra_noise_rows:
        # get year_id
        cur.execute("SELECT id FROM years WHERE fiscal_year = ?", (fy,))
        (year_id,) = cur.fetchone()
        cur.execute(
            "INSERT OR IGNORE INTO tax_components (year_id, component_type, amount_mil) VALUES (?,?,?)",
            (year_id, ctype, amt),
        )

    # Indices to speed up agent queries
    cur.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_tax_components_year ON tax_components(year_id);
        CREATE INDEX IF NOT EXISTS idx_tax_components_type ON tax_components(component_type);
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for agentic evaluation")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite database will be written")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
