import argparse
import os
import sqlite3
import random

"""
Synthetic Database Generator — AUGMENTED VERSION
================================================
This script creates a *richer* SQLite database compared with the minimal
`synthetic_db_generator.py`.  More tables, extra rows, and an additional layer
of indirection are introduced in order to make tool-based reasoning harder for
an autonomous agent.

Schema Overview
---------------
1. valuation_periods
   -----------------
   id      INTEGER PRIMARY KEY AUTOINCREMENT
   year    INTEGER UNIQUE              -- e.g. 2014

2. valuation_movements
   --------------------
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   period_id     INTEGER NOT NULL      -- FK → valuation_periods(id)
   movement_type TEXT    NOT NULL      -- "increase" | "decrease"
   amount        INTEGER NOT NULL      -- signed integer

3. valuation_balances
   ------------------
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   period_id     INTEGER NOT NULL      -- FK → valuation_periods(id)
   balance_type  TEXT    NOT NULL      -- "start_balance" | "end_balance"
   amount        INTEGER NOT NULL      -- positive integer

4. (Distractor) pension_plan_funding
   ---------------------------------
   id        INTEGER PRIMARY KEY AUTOINCREMENT
   year      INTEGER
   funding   REAL

Only tables (1)-(3) are required to compute the final answer, but table (4) is
added purely as noise.

Data Population
---------------
• Years 2010-2018 are inserted so that the sought-after 2014 records are buried
  among unrelated entries.
• For 2012-2014, *true* numbers from the original markdown table are preserved
  so that calculations remain valid:
      Year   Decrease   End Balance   Increase (for completeness)
      2012   -2059      19520         2014
      2013   -5965      13555         2014
      2014   -3176      10379         2014
• For the other years, pseudo-random but plausible figures are generated using
  a fixed RNG seed for determinism.
"""

# -----------------------------------------------------------------------------
# Constants with the ground-truth rows for 2012-2014
# -----------------------------------------------------------------------------
GROUND_TRUTH_ROWS = {
    2012: {"decrease": -2059, "increase": 2014, "end_balance": 19520},
    2013: {"decrease": -5965, "increase": 2014, "end_balance": 13555},
    2014: {"decrease": -3176, "increase": 2014, "end_balance": 10379},
}

# Years we will insert (makes the dataset larger & noisier)
YEARS_TO_CREATE = list(range(2010, 2019))  # 2010 … 2018 inclusive

# -----------------------------------------------------------------------------
# Database creation helpers
# -----------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Emit DDL statements to build the augmented schema."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS pension_plan_funding;
        DROP TABLE IF EXISTS valuation_balances;
        DROP TABLE IF EXISTS valuation_movements;
        DROP TABLE IF EXISTS valuation_periods;

        CREATE TABLE valuation_periods (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE
        );

        CREATE TABLE valuation_movements (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id     INTEGER NOT NULL,
            movement_type TEXT    NOT NULL,
            amount        INTEGER NOT NULL,
            FOREIGN KEY (period_id) REFERENCES valuation_periods(id)
        );

        CREATE TABLE valuation_balances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id     INTEGER NOT NULL,
            balance_type  TEXT    NOT NULL,
            amount        INTEGER NOT NULL,
            FOREIGN KEY (period_id) REFERENCES valuation_periods(id)
        );

        -- Completely unrelated (distractor) table
        CREATE TABLE pension_plan_funding (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER,
            funding REAL
        );
        """
    )


def _populate_data(cur: sqlite3.Cursor):
    """Insert rows into all tables (ground truth + distractors)."""

    rng = random.Random(42)  # deterministic pseudo-randomness

    # 1️⃣  valuation_periods ---------------------------------------------------
    for yr in YEARS_TO_CREATE:
        cur.execute("INSERT INTO valuation_periods (year) VALUES (?);", (yr,))

    # Helper to get period_id from year (since we just inserted them)
    cur.execute("SELECT id, year FROM valuation_periods;")
    period_map = {year: pid for pid, year in cur.fetchall()}

    # 2️⃣  valuation_movements & balances -------------------------------------
    for yr in YEARS_TO_CREATE:
        pid = period_map[yr]

        if yr in GROUND_TRUTH_ROWS:
            # Insert the TRUE data for critical years 2012-2014
            data = GROUND_TRUTH_ROWS[yr]
            decrease = data["decrease"]
            increase = data["increase"]
            end_bal = data["end_balance"]
        else:
            # Generate plausible but irrelevant figures
            decrease = -rng.randint(1000, 7000)
            increase = rng.randint(1500, 4000)
            # Naïve balance calc so that numbers look consistent & positive
            end_bal = rng.randint(10000, 25000)

        # movements
        cur.executemany(
            "INSERT INTO valuation_movements (period_id, movement_type, amount) VALUES (?, ?, ?);",
            [
                (pid, "increase", increase),
                (pid, "decrease", decrease),
            ],
        )

        # balances: fabricate a start_balance too (noise)
        start_bal = end_bal - increase - decrease
        cur.executemany(
            "INSERT INTO valuation_balances (period_id, balance_type, amount) VALUES (?, ?, ?);",
            [
                (pid, "start_balance", start_bal),
                (pid, "end_balance", end_bal),
            ],
        )

    # 3️⃣  pension_plan_funding (purely distractor) ---------------------------
    for yr in YEARS_TO_CREATE:
        cur.execute(
            "INSERT INTO pension_plan_funding (year, funding) VALUES (?, ?);",
            (yr, rng.uniform(10.0, 250.0)),
        )


# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic finance DB created at: {args.output}")


if __name__ == "__main__":
    main()
