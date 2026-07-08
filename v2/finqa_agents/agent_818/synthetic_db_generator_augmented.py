import argparse
import sqlite3
from typing import List, Tuple

"""
Synthetic DB Generator – Augmented Version
=========================================
This script builds a *richer* SQLite database than the minimal version that
existed in `synthetic_db_generator.py`.  The goal is to preserve the facts
necessary to compute the correct answer while surrounding them with
additional, potentially distracting, information and a more fragmented
schema that forces a multi-hop retrieval strategy.

Schema
------
1. scenario_shift
   ------------------------------
   id INTEGER PRIMARY KEY
   bp_shift INTEGER NOT NULL            -- size of parallel rate move (basis points)
   description TEXT                     -- human description (not used by solver)

2. annual_interest_sensitivity
   ----------------------------------------------
   year INTEGER NOT NULL               -- fiscal year (e.g. 2011)
   scenario_id INTEGER NOT NULL        -- FK -> scenario_shift(id)
   core_interest_increase_mil REAL     -- Increase in consolidated interest cost
   jv_interest_increase_mil REAL       -- Increase in JV interest cost (distractor)
   PRIMARY KEY (year, scenario_id)

   Only `core_interest_increase_mil` for the 100-bp scenario is ultimately
   required, but we inject many extra rows and another numeric column to make
   tool design and reasoning less trivial.

3. debt_instruments (irrelevant for the core task, purely noise)
   -------------------------------------------------------------
   id INTEGER PRIMARY KEY
   instrument_name TEXT
   coupon REAL
   maturity_year INTEGER

The augmented dataset purposefully contains:
• Multiple scenarios (50 bp, 100 bp, 150 bp) – the agent must pick the right
  one (100 bp).
• Sensitivity figures for several years (2009-2013) – the agent must average
  only 2010 & 2011.
• Extra table `debt_instruments` – completely irrelevant, might lure a weak
  policy.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS scenario_shift (
            id INTEGER PRIMARY KEY,
            bp_shift INTEGER NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS annual_interest_sensitivity (
            year INTEGER NOT NULL,
            scenario_id INTEGER NOT NULL,
            core_interest_increase_mil REAL NOT NULL,
            jv_interest_increase_mil REAL NOT NULL,
            PRIMARY KEY (year, scenario_id),
            FOREIGN KEY (scenario_id) REFERENCES scenario_shift(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_instruments (
            id INTEGER PRIMARY KEY,
            instrument_name TEXT,
            coupon REAL,
            maturity_year INTEGER
        );
        """
    )

    conn.commit()


def populate_scenario_shift(conn: sqlite3.Connection) -> None:
    scenarios: List[Tuple[int, int, str]] = [
        (1, 100, "Parallel 100-bp upward shift across entire curve"),
        (2, 50, "Parallel 50-bp upward shift"),
        (3, 150, "Parallel 150-bp upward shift"),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO scenario_shift (id, bp_shift, description) VALUES (?, ?, ?);",
        scenarios,
    )
    conn.commit()


def populate_interest_sensitivity(conn: sqlite3.Connection) -> None:
    """Insert both relevant and irrelevant sensitivity rows."""
    rows: List[Tuple[int, int, float, float]] = [
        # ----- 100-bp scenario (id = 1) -----
        (2011, 1, 12.3, 4.8),  # Relevant – consolidated figure is 12.3
        (2010, 1, 11.0, 6.7),  # Relevant – consolidated figure is 11.0
        # Noise for 100-bp scenario
        (2012, 1, 14.1, 5.2),
        (2009, 1, 10.5, 4.4),

        # ----- 50-bp scenario (id = 2) – distractor -----
        (2011, 2, 6.1, 2.4),
        (2010, 2, 5.5, 3.3),

        # ----- 150-bp scenario (id = 3) – distractor -----
        (2011, 3, 18.4, 7.1),
        (2010, 3, 16.6, 9.8),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO annual_interest_sensitivity
            (year, scenario_id, core_interest_increase_mil, jv_interest_increase_mil)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def populate_debt_instruments(conn: sqlite3.Connection) -> None:
    """Populate an irrelevant table to increase DB size / noise."""
    instruments = [
        (1, "Senior Unsecured Note 5.75%", 5.75, 2025),
        (2, "Trust Preferred Securities 5.61%", 5.61, 2035),
        (3, "Revolving Credit Facility", 3.25, 2014),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO debt_instruments (id, instrument_name, coupon, maturity_year) VALUES (?, ?, ?, ?);",
        instruments,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create augmented synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    # Build the database
    conn = sqlite3.connect(args.output)

    create_schema(conn)
    populate_scenario_shift(conn)
    populate_interest_sensitivity(conn)
    populate_debt_instruments(conn)  # purely noise

    conn.close()
    print(f"Augmented synthetic finance DB successfully written to {args.output}.")


if __name__ == "__main__":
    main()
