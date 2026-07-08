import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import List, Tuple

#####################################################################
# Synthetic DB (augmented version)
# -------------------------------------------------------------------
# The schema is deliberately more granular than the minimal one that
# was required in the basic environment.  The data that the agent
# ultimately needs – the *gross* balance snapshots for FY-2011 year-end
# and FY-2012 year-end – are now stored only after several levels of
# indirection (period -> component -> balance table).  In addition we
# seed plenty of “distractor” rows that are not relevant to the
# question so that a naïve strategy such as “take the first two rows”
# will fail.
#####################################################################

# -------------------------------------------------------------------
# Helper functions for pseudo-random but deterministic data generation
# -------------------------------------------------------------------

RNG = random.Random(42)  # deterministic seed so the DB is reproducible


def _random_amount(base: int, spread: int = 5000) -> int:
    """Return *base* plus a random integer in ±spread."""
    return base + RNG.randint(-spread, spread)


# -------------------------------------------------------------------
# Schema & seed data definitions
# -------------------------------------------------------------------

PERIODS: List[Tuple[str, str]] = [
    # period_date ──────────  label used in description fields
    ("2009-10-02", "balance at october 2 2009"),
    ("2010-10-01", "balance at october 1 2010"),
    ("2011-09-30", "balance at september 30 2011"),  # ← target “old” value
    ("2012-09-28", "balance at september 28 2012"),  # ← target “new” value
    ("2013-09-27", "balance at september 27 2013"),
]

COMPONENTS = [
    ("Gross"),         # id 1 – the one that matters for the task
    ("State portion"),
    ("Foreign portion"),
    ("Other"),
]

# The authoritative numbers that matter for the task
TARGET_GROSS_AMOUNTS = {
    "2011-09-30": 32136,
    "2012-09-28": 52380,
}


# -------------------------------------------------------------------
# Database construction
# -------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any pre-existing objects so that running the script twice is OK
    cur.executescript(
        """
        DROP TABLE IF EXISTS unrecognized_tax_benefit_balances;
        DROP TABLE IF EXISTS components;
        DROP TABLE IF EXISTS periods;
        """
    )

    # Periods table – one row per reporting date
    cur.execute(
        """
        CREATE TABLE periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_date   TEXT NOT NULL UNIQUE,   -- ISO date string
            label         TEXT NOT NULL           -- human readable description
        );
        """
    )

    # Components table – granularity within the gross balance
    cur.execute(
        """
        CREATE TABLE components (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        );
        """
    )

    # Main fact table relating period + component to an amount
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefit_balances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id     INTEGER NOT NULL,
            component_id  INTEGER NOT NULL,
            amount        INTEGER NOT NULL,  -- thousands of USD
            FOREIGN KEY(period_id)    REFERENCES periods(id),
            FOREIGN KEY(component_id) REFERENCES components(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed lookup tables first
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO periods (period_date, label) VALUES (?, ?)", PERIODS)
    cur.executemany("INSERT INTO components (name) VALUES (?)", [(c,) for c in COMPONENTS])

    # Build a helper mapping from value → surrogate key IDs just inserted
    cur.execute("SELECT id, period_date FROM periods")
    period_id_by_date = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM components")
    component_id_by_name = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Seed the fact table with both the *important* rows and a lot of
    # distractors.
    # ------------------------------------------------------------------
    rows: List[Tuple[int, int, int]] = []

    for period_date, _label in PERIODS:
        for comp_name in COMPONENTS:
            if comp_name == "Gross" and period_date in TARGET_GROSS_AMOUNTS:
                amount = TARGET_GROSS_AMOUNTS[period_date]
            else:
                # Generate noise values roughly centred around 10-20k
                amount = _random_amount(base=18000, spread=6000)

            rows.append(
                (
                    period_id_by_date[period_date],
                    component_id_by_name[comp_name],
                    amount,
                )
            )

    cur.executemany(
        """
        INSERT INTO unrecognized_tax_benefit_balances (period_id, component_id, amount)
        VALUES (?, ?, ?)
        """,
        rows,
    )

    # Optional optimisation: simple indices
    cur.executescript(
        """
        CREATE INDEX idx_uf_period ON unrecognized_tax_benefit_balances(period_id);
        CREATE INDEX idx_uf_component ON unrecognized_tax_benefit_balances(component_id);
        """
    )

    conn.commit()
    conn.close()


# -------------------------------------------------------------------
# Entry-point – CLI wrapper so the evaluation harness can invoke it
# -------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB that encodes unrecognised tax benefit balances across multiple components and periods.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
