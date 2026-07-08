import argparse
import random
import sqlite3
from pathlib import Path

"""
Creates an *augmented* SQLite database that models company-level retirement
plan contributions at a quarterly granularity.  Additional companies, plan
types and decoy rows are inserted so that an agent must perform multiple hops
(company –> plan –> quarter –> aggregate) to obtain the information that leads
to the final answer.

Schema
------
companies(
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
)

retirement_plans(
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    plan_type TEXT NOT NULL,      -- e.g. "401k", "Pension"
    FOREIGN KEY(company_id) REFERENCES companies(id)
)

contributions(
    id INTEGER PRIMARY KEY,
    plan_id INTEGER NOT NULL,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,     -- 1 .. 4
    amount INTEGER NOT NULL,      -- in whole dollars
    FOREIGN KEY(plan_id) REFERENCES retirement_plans(id)
)

Only one specific plan (id=1, type="401k") of *American Tower Corporation*
contains the contributions that matter for the question.  All other rows are
noise to increase difficulty.
"""


AMERICAN_TOWER = "American Tower Corporation"

# --- deterministic helper so that generated DB is stable --------------

def seeded_randint(a: int, b: int) -> int:
    """Return a deterministic pseudo-random integer for reproducibility."""
    return random.randint(a, b)


def build_db(db_path: Path):
    # Always start from a clean database file
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE retirement_plans (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            plan_type TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE contributions (
            id INTEGER PRIMARY KEY,
            plan_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES retirement_plans(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate companies
    # ------------------------------------------------------------------
    companies = [
        (1, AMERICAN_TOWER),
        (2, "Imaginary Networks Inc"),
        (3, "Generic Holdings LLC"),
    ]
    cur.executemany("INSERT INTO companies(id, name) VALUES (?, ?)", companies)

    # ------------------------------------------------------------------
    # Populate retirement_plans
    # ------------------------------------------------------------------
    plans = [
        # (id, company_id, plan_type)
        (1, 1, "401k"),      # <-- Relevant plan
        (2, 1, "Pension"),   # decoy
        (3, 2, "401k"),
        (4, 3, "401k"),
        (5, 2, "DeferredComp"),
    ]
    cur.executemany(
        "INSERT INTO retirement_plans(id, company_id, plan_type) VALUES (?, ?, ?)",
        plans,
    )

    # ------------------------------------------------------------------
    # Populate contributions
    # ------------------------------------------------------------------
    rows = []

    # Ground-truth quarterly amounts for American Tower 401k (plan 1)
    # 2002 total = 979,000  →  split into four uneven quarters
    rows.extend(
        [
            (None, 1, 2002, 1, 250_000),
            (None, 1, 2002, 2, 250_000),
            (None, 1, 2002, 3, 240_000),
            (None, 1, 2002, 4, 239_000),
        ]
    )
    # 2001 total = 1,540,000
    rows.extend(
        [
            (None, 1, 2001, 1, 400_000),
            (None, 1, 2001, 2, 380_000),
            (None, 1, 2001, 3, 380_000),
            (None, 1, 2001, 4, 380_000),
        ]
    )

    # Add some noise for other plans / companies (years 2001-2002)
    random.seed(42)
    for plan_id in (2, 3, 4, 5):
        for yr in (2001, 2002):
            for q in range(1, 5):
                amount = seeded_randint(50_000, 500_000)
                rows.append((None, plan_id, yr, q, amount))

    cur.executemany(
        "INSERT INTO contributions(id, plan_id, year, quarter, amount) VALUES (?, ?, ?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


# ----------------------------- CLI entry point -------------------------

def parse_args():
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite DB file to create/overwrite.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_db(Path(args.output))
