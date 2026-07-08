import sqlite3
import argparse
import os
import random
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator creates a richer SQLite schema modelling
several aspects of the disclosure around gross unrecognised tax benefits.  The
schema is deliberately split into multiple inter-related tables so that an
agent must perform extra hops (e.g., resolve a fiscal_year_id first, then look
up balances, then compute a percentage change) rather than reading a single
row from one table.

Tables created
==============
1. fiscal_years
   • id            – surrogate key
   • fiscal_year   – 4-digit year (e.g. 2011)
   • start_date    – ISO date string (YYYY-MM-DD)
   • end_date      – ISO date string (YYYY-MM-DD)

2. tax_benefit_balances
   • id               – surrogate key
   • fiscal_year_id   – FK → fiscal_years(id)
   • balance_type     – TEXT: 'opening' or 'closing'
   • amount_thousands – INTEGER amount in thousands of USD

3. tax_benefit_movements   (distractor but realistic)
   • id
   • fiscal_year_id        – FK
   • category              – description (increase_prior_years, …)
   • amount_thousands      – INTEGER

4. jurisdictions           (completely irrelevant for the target answer)
   • id
   • name
   • first_open_tax_year

Only the first two tables are strictly required to answer the question, but
the additional ones provide misleading paths and noise for the agent.

For years 2009-2013 random* but plausible numbers are generated, **except** for
FY-2011 where the precise values from the disclosure are hard-coded so that the
correct answer (61.5 % increase) remains recoverable.
"""

###############################################################################
# Helper functions
###############################################################################

def _rnd(min_val: int, max_val: int) -> int:
    """Return a random integer between min_val and max_val (inclusive)."""
    return random.randint(min_val, max_val)

###############################################################################
# DB generation logic
###############################################################################

def generate_db(path: str) -> None:
    # Ensure directory exists and start from a clean slate
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable FK constraints for sanity (not strictly needed)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # Schema creation
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL UNIQUE,
            start_date TEXT NOT NULL,
            end_date   TEXT NOT NULL
        );

        CREATE TABLE tax_benefit_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            balance_type TEXT CHECK(balance_type IN ('opening','closing')) NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );

        CREATE TABLE tax_benefit_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );

        CREATE TABLE jurisdictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            first_open_tax_year INTEGER NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate fiscal years 2009-2013
    # ---------------------------------------------------------------------
    fy_rows = []
    for fy in range(2009, 2014):
        # Company uses Oct-01 – Sep-30 fiscal calendar
        start = datetime(fy - 1, 10, 1).strftime("%Y-%m-%d")
        end = datetime(fy, 9, 30).strftime("%Y-%m-%d")
        fy_rows.append((fy, start, end))
    cur.executemany(
        "INSERT INTO fiscal_years (fiscal_year, start_date, end_date) VALUES (?,?,?);",
        fy_rows,
    )

    # Fetch the mapping fiscal_year → id for FK insertion
    cur.execute("SELECT fiscal_year, id FROM fiscal_years;")
    fy_id_map = {row[0]: row[1] for row in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Insert opening/closing balances
    # ---------------------------------------------------------------------
    balance_rows = []
    for fy in range(2009, 2014):
        fy_id = fy_id_map[fy]
        if fy == 2011:
            opening, closing = 19900, 32136  # values from disclosure (in thousands)
        else:
            # Generate plausible noise that will *not* accidentally equal 2011 figures
            opening = _rnd(15000, 25000)
            # Ensure some arbitrary movement (+/- 5-50 %)
            delta_pct = random.uniform(-0.3, 0.5)
            closing = int(round(opening * (1 + delta_pct)))
        balance_rows.extend([
            (fy_id, 'opening', opening),
            (fy_id, 'closing', closing),
        ])

    cur.executemany(
        "INSERT INTO tax_benefit_balances (fiscal_year_id, balance_type, amount_thousands) VALUES (?,?,?);",
        balance_rows,
    )

    # ---------------------------------------------------------------------
    # Insert movements (purely decorative/distractor)
    # ---------------------------------------------------------------------
    movement_categories = [
        'increase_prior_years',
        'increase_current_year',
        'decrease_settlements',
        'decrease_statute_lapse',
    ]

    movement_rows = []
    for fy in range(2009, 2014):
        fy_id = fy_id_map[fy]
        for cat in movement_categories:
            # FY-2011 uses real values; others are random
            if fy == 2011:
                real_map = {
                    'increase_prior_years': 935,
                    'increase_current_year': 11334,
                    'decrease_settlements': -2014,
                    'decrease_statute_lapse': 33,  # (33) in note displayed as positive 33 reduction
                }
                amt = real_map[cat]
            else:
                amt = _rnd(-5000, 12000)
            movement_rows.append((fy_id, cat, amt))

    cur.executemany(
        "INSERT INTO tax_benefit_movements (fiscal_year_id, category, amount_thousands) VALUES (?,?,?);",
        movement_rows,
    )

    # ---------------------------------------------------------------------
    # Jurisdictions table (irrelevant but present in narrative)
    # ---------------------------------------------------------------------
    jurisdictions = [
        ('United States', 1998),
        ('California', 2002),
        ('Iowa', 2002),
        ('Singapore', 2011),
        ('Canada', 2004),
    ]
    cur.executemany(
        "INSERT INTO jurisdictions (name, first_open_tax_year) VALUES (?,?);",
        jurisdictions,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance SQLite database",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Where to store the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
