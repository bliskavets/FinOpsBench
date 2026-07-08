import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic database generator for the pension-return scenario.

This version purposefully explodes the schema compared with the minimal
one so that an agent needs to perform a few hops (join look-ups, filtering
etc.) in order to obtain the information required for the final answer.

Schema overview
---------------
1. plans
   --------
   plan_id        INTEGER  PRIMARY KEY
   plan_name      TEXT     (human readable unique name)
   region         TEXT     ("US" | "Foreign")
   plan_type      TEXT     ("pension" | "postretirement")
   currency       TEXT     (ISO 4217 – we keep everything in USD here but
                            populate the column to create noise)

2. expected_returns
   -----------------
   plan_id        INTEGER  FK → plans(plan_id)
   year           INTEGER
   exp_return_mn  REAL     (expected return, *millions* of the currency of
                            the plan – all the relevant ones happen to be
                            USD)
   PRIMARY KEY (plan_id, year)

3. actual_returns   (not needed for the answer but useful distraction)
   ----------------
   plan_id        INTEGER  FK → plans(plan_id)
   year           INTEGER
   act_return_mn  REAL
   PRIMARY KEY (plan_id, year)

4. fx_rates         (noise only – never referenced by the correct plan)
   --------------
   year           INTEGER
   currency       TEXT     (ISO code)
   usd_rate       REAL     (how many units of *currency* one USD buys)
   PRIMARY KEY (year, currency)

The data that really matters for the target question is the pair of rows
in `expected_returns` for plan = "Foreign Pension" and years 2007 / 2008
with values 477 and 487 (USD millions).  Everything else is either
alternative plans, other years or entirely irrelevant tables to increase
the search space.
"""

# ---------------------------------------------------------------------------
# Helper functions used only inside the generator
# ---------------------------------------------------------------------------

def _ensure_fresh_db(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id     INTEGER PRIMARY KEY,
            plan_name   TEXT UNIQUE,
            region      TEXT,
            plan_type   TEXT,
            currency    TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expected_returns (
            plan_id        INTEGER,
            year           INTEGER,
            exp_return_mn  REAL,
            PRIMARY KEY (plan_id, year),
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE actual_returns (
            plan_id        INTEGER,
            year           INTEGER,
            act_return_mn  REAL,
            PRIMARY KEY (plan_id, year),
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fx_rates (
            year      INTEGER,
            currency  TEXT,
            usd_rate  REAL,
            PRIMARY KEY (year, currency)
        );
        """
    )


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_plans(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert a deterministic set of plans and return mapping list (id, name)."""
    plans = [
        (1, "US Pension", "US", "pension", "USD"),
        (2, "US Postretirement", "US", "postretirement", "USD"),
        (3, "Foreign Pension", "Foreign", "pension", "USD"),  # <-- relevant
        (4, "Foreign Postretirement", "Foreign", "postretirement", "USD"),
        # Some additional decoy plans
        (5, "LatAm Pension", "Foreign", "pension", "BRL"),
        (6, "EU Pension", "Foreign", "pension", "EUR"),
    ]
    cur.executemany(
        "INSERT INTO plans (plan_id, plan_name, region, plan_type, currency) VALUES (?, ?, ?, ?, ?);",
        plans,
    )
    return [(row[0], row[1]) for row in plans]


def _generate_expected_returns(cur: sqlite3.Cursor):
    """Populate expected_returns for each plan between 2005-2010 (inclusive)."""
    years = list(range(2005, 2011))

    # Hard-code the correct data for the *Foreign Pension* plan (id 3)
    specific_data = {
        2006: 384.0,
        2007: 477.0,
        2008: 487.0,
    }

    # Helper: random but plausible value generator for the distractor rows
    def rand_val(base: float) -> float:
        return round(random.uniform(base * 0.9, base * 1.1), 1)

    # Iterate through all plans
    cur.execute("SELECT plan_id, plan_name FROM plans;")
    for plan_id, plan_name in cur.fetchall():
        for yr in years:
            if plan_id == 3 and yr in specific_data:
                val = specific_data[yr]
            else:
                # Generate noise values – keep them in the same order of magnitude
                base = 1000.0 if "US" in plan_name else 500.0
                val = rand_val(base + (yr - 2005) * 20)

            cur.execute(
                "INSERT INTO expected_returns (plan_id, year, exp_return_mn) VALUES (?, ?, ?);",
                (plan_id, yr, val),
            )


def _generate_actual_returns(cur: sqlite3.Cursor):
    years = list(range(2005, 2011))
    cur.execute("SELECT plan_id FROM plans;")
    plan_ids = [row[0] for row in cur.fetchall()]

    for pid in plan_ids:
        for yr in years:
            # Totally unrelated random numbers – pure distraction
            cur.execute(
                "INSERT INTO actual_returns (plan_id, year, act_return_mn) VALUES (?, ?, ?);",
                (pid, yr, round(random.uniform(-1000, 1500), 1)),
            )


def _generate_fx_rates(cur: sqlite3.Cursor):
    years = list(range(2005, 2011))
    currencies = ["USD", "EUR", "BRL", "JPY", "GBP"]
    for yr in years:
        for curr in currencies:
            # USD rate for USD is trivially 1, others random but fixed seed makes it reproducible
            rate = 1.0 if curr == "USD" else round(random.uniform(0.2, 1.5), 4)
            cur.execute(
                "INSERT INTO fx_rates (year, currency, usd_rate) VALUES (?, ?, ?);",
                (yr, curr, rate),
            )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    """Create an augmented SQLite database populated with deterministic + random noise."""

    # Make results reproducible during grading
    random.seed(42)

    _ensure_fresh_db(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_plans(cur)
    _generate_expected_returns(cur)
    _generate_actual_returns(cur)
    _generate_fx_rates(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database with multiple tables and distractors",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
