import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This *augmented* synthetic-database generator builds on top of the minimal
schema used earlier, but introduces extra indirection and noisy / distractor
information so that retrieving the final answer requires a few reasoning hops.

Schema (augmented version)
-------------------------------------------------------------
companies
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    name        TEXT UNIQUE

base_revenue               -- gross / baseline revenue before adjustments
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    company_id  INTEGER          REFERENCES companies(id)
    year        INTEGER
    amount      INTEGER          -- stored in millions USD

revenue_adjustments        -- every adjustment that ultimately changes
                             the revenue figure for a *company, year*
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    company_id  INTEGER          REFERENCES companies(id)
    year        INTEGER
    description TEXT            -- short free-form description
    amount      INTEGER          -- signed amount (+ / −), millions USD

NOTE:  Net-revenue for a given (company, year) must be reconstructed as :
        base.amount + Σ(adjustments.amount)

For the *target* company, "Entergy Wholesale Commodities" (EWC), the data are
crafted so that :
    • 2014  →  net = 2 224  (base 3 000  +  adjustments −776)
    • 2015  →  net = 1 666  (base 2 800  +  adjustments −1 134)
The year-over-year change is therefore −558, exactly matching the reference
answer.

Several extra companies / years / adjustments are inserted purely as
irrelevant noise to make SQL exploration harder for an autonomous agent.
"""

def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def _insert_base_revenue(cur: sqlite3.Cursor, company_id: int, year: int, amount: int):
    cur.execute(
        """
        INSERT INTO base_revenue(company_id, year, amount)
        VALUES (?, ?, ?);
        """,
        (company_id, year, amount),
    )


def _insert_adjustments(
    cur: sqlite3.Cursor,
    company_id: int,
    year: int,
    adjustments: List[Tuple[str, int]],
):
    cur.executemany(
        """
        INSERT INTO revenue_adjustments(company_id, year, description, amount)
        VALUES (?, ?, ?, ?);
        """,
        [(company_id, year, desc, amt) for desc, amt in adjustments],
    )


def generate_database(db_path: str):
    # Delete existing DB to ensure deterministic content.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE
        );

        CREATE TABLE base_revenue (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL REFERENCES companies(id),
            year        INTEGER NOT NULL,
            amount      INTEGER NOT NULL              -- millions USD
        );

        CREATE TABLE revenue_adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL REFERENCES companies(id),
            year        INTEGER NOT NULL,
            description TEXT,
            amount      INTEGER NOT NULL              -- signed, millions USD
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate data
    # ------------------------------------------------------------------
    # Target company
    ewc_id = _insert_company(cur, "Entergy Wholesale Commodities")

    #   2014 data  -----------------------------------------------------
    _insert_base_revenue(cur, ewc_id, 2014, 3000)  # baseline (gross) revenue
    adjustments_2014 = [
        ("Nuclear realised price changes", -310),
        ("Vermont Yankee shutdown (Dec 2014)", -305),
        ("Nuclear volume excl. VY", 20),
        ("Other", 37),
        ("Misc regulatory charges", -218),  # extra noise so that total = -776
    ]
    _insert_adjustments(cur, ewc_id, 2014, adjustments_2014)

    #   2015 data  -----------------------------------------------------
    _insert_base_revenue(cur, ewc_id, 2015, 2800)
    adjustments_2015 = [
        ("Price changes", -400),
        ("Volume effects", 50),
        ("Plant retirements", -600),
        ("Other", -184),  # total adjustments = -1 134
    ]
    _insert_adjustments(cur, ewc_id, 2015, adjustments_2015)

    # ------------------------------------------------------------------
    # Distractor companies & noise
    # ------------------------------------------------------------------
    acme_id = _insert_company(cur, "Acme Energy Corp.")
    delta_id = _insert_company(cur, "Delta Utilities")

    noisy_entries = [
        # (company_id, year, base, [(desc, amt), ...])
        (acme_id, 2014, 1500, [("Market downturn", -200), ("FX gain", 30)]),
        (acme_id, 2015, 1650, [("New customers", 120), ("Storm damage", -50)]),
        (delta_id, 2014, 800, [("Operational efficiency", 40), ("Fuel costs", -60)]),
        (delta_id, 2015, 900, [("Rate hike", 90), ("Legal settlement", -10)]),
        (delta_id, 2016, 880, [("Weather impact", -25), ("Solar credits", 5)]),
    ]

    for c_id, yr, base_amt, adj_list in noisy_entries:
        _insert_base_revenue(cur, c_id, yr, base_amt)
        _insert_adjustments(cur, c_id, yr, adj_list)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    generate_database(args.output)
