import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the original minimal version.  The
schema is deliberately split across several related tables so that an agent
must perform multiple hops (lookup → combine → derive) in order to obtain the
information needed to answer the question:
    "What was total mainline operating expenses for 2014?"

Schema overview
===============
1. expense_components
   • component_id (PK) – integer
   • name          – text, unique (e.g. "Fuel", "Labor", ...)
   • category      – text (used only for distraction / realism)

2. yearly_expense_details
   • year          – integer
   • component_id  – integer (FK → expense_components.component_id)
   • amount_millions      – real  (USD-millions)
   • percent_total        – real  (percentage that the component represents
                                 of *total* mainline operating expenses)
   (PK on year + component_id)

3. fuel_stats
   • year          – integer PRIMARY KEY
   • gallons_millions      – integer
   • avg_price_per_gallon  – real  (USD)

Only a subset of the information (Fuel rows for 2014 & 2015) is actually
required to deduce the target answer; the rest exists to add noise.
"""

###############################################################################
# Helper functions
###############################################################################

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # 1️⃣  Components master table ------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_components (
            component_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category TEXT
        );
        """
    )

    # 2️⃣  Yearly expense details -------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_expense_details (
            year INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            percent_total REAL NOT NULL,
            PRIMARY KEY (year, component_id),
            FOREIGN KEY (component_id) REFERENCES expense_components(component_id)
        );
        """
    )

    # 3️⃣  Fuel-specific operational stats (a red-herring for the agent) -----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_stats (
            year INTEGER PRIMARY KEY,
            gallons_millions INTEGER,
            avg_price_per_gallon REAL
        );
        """
    )

    con.commit()


def seed_components(con: sqlite3.Connection):
    components = [
        (1, "Fuel", "Operating Cost"),
        (2, "Labor", "Operating Cost"),
        (3, "Maintenance", "Operating Cost"),
        (4, "AircraftRent", "Operating Cost"),
        (5, "Depreciation", "Operating Cost"),
        (6, "Other", "Operating Cost"),
    ]
    con.executemany(
        """
        INSERT OR IGNORE INTO expense_components (component_id, name, category)
        VALUES (?, ?, ?);
        """,
        components,
    )
    con.commit()


def seed_expense_details(con: sqlite3.Connection):
    cur = con.cursor()

    # --- Ground-truth years (2014 & 2015) ---------------------------------
    explicit_rows = [
        # year, component_id, amount_millions, percent_total
        (2014, 1, 10592, 33.2),  # Fuel – critical for the answer
        (2014, 2, 8295, 26.0),
        (2014, 3, 4532, 14.2),
        (2014, 4, 2552, 8.0),
        (2014, 5, 2106, 6.6),
        (2014, 6, 3828, 12.0),

        (2015, 1, 6226, 21.6),  # Fuel
        (2015, 2, 8992, 31.2),
        (2015, 3, 4007, 13.9),
        (2015, 4, 2998, 10.4),
        (2015, 5, 2508, 8.7),
        (2015, 6, 4091, 14.2),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO yearly_expense_details
            (year, component_id, amount_millions, percent_total)
        VALUES (?, ?, ?, ?);
        """,
        explicit_rows,
    )

    # --- Add *additional* noisy data for other years (2010-2013, 2016-2018) --
    noise_years = list(range(2010, 2014)) + list(range(2016, 2019))
    for yr in noise_years:
        total = randint(26000, 34000)  # random-ish total operating expenses

        # Random percentage splits – must sum to 100
        # We'll generate 6 random numbers, normalise, then assign.
        raw = [uniform(5, 35) for _ in range(6)]
        s = sum(raw)
        percentages = [round(100 * r / s, 1) for r in raw]
        # Adjust last element to ensure exact 100 (avoid floating sum issues)
        delta = 100 - sum(percentages)
        percentages[-1] += delta

        for comp_id, pct in zip(range(1, 7), percentages):
            amt = round(total * pct / 100.0)
            cur.execute(
                """
                INSERT OR REPLACE INTO yearly_expense_details
                    (year, component_id, amount_millions, percent_total)
                VALUES (?, ?, ?, ?);
                """,
                (yr, comp_id, amt, pct),
            )

    con.commit()


def seed_fuel_stats(con: sqlite3.Connection):
    rows = [
        # year, gallons (millions), avg price / gallon
        (2014, 3644, 2.91),
        (2015, 3611, 1.72),
    ]

    # noise rows
    rows += [
        (2013, 3650, 3.05),
        (2016, 3600, 1.58),
        (2017, 3620, 1.74),
    ]

    con.executemany(
        """
        INSERT OR REPLACE INTO fuel_stats (year, gallons_millions, avg_price_per_gallon)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    con.commit()


def build_database(db_path: Path):
    # Ensure directory exists so SQLite can create the file
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as con:
        create_schema(con)
        seed_components(con)
        seed_expense_details(con)
        seed_fuel_stats(con)

###############################################################################
# CLI entry-point
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default="synthetic_finance.db",
        help="Path where the augmented finance SQLite DB will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)
