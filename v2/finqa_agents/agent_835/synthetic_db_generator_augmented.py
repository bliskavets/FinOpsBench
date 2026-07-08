import argparse
import random
import sqlite3
from pathlib import Path

"""
A richer synthetic database that captures pension-related expenses across
multiple dimensions (region, year, and plan-type).  The schema is purposely
normalized so that an autonomous agent has to negotiate several JOINs (which
it cannot do directly – it has to rely on the higher-level helper tools that
will be exposed in *tools_augmented.py*).

Schema
======
1. regions(id PK, name UNIQUE)                     – geographical areas
2. calendar_years(id PK, year UNIQUE)             – fiscal years
3. plan_types(id PK, code UNIQUE, description)    – DC / DB / PR / …
4. plan_expenses(
       region_id      FK → regions(id),
       year_id        FK → calendar_years(id),
       plan_type_id   FK → plan_types(id),
       amount         REAL NOT NULL,              – expressed in millions USD
       currency       TEXT NOT NULL DEFAULT 'USD',
       PRIMARY KEY(region_id, year_id, plan_type_id)
   )

Only *some* of the rows are actually needed for the target question but many
additional distractors are inserted so that the environment looks realistic
and the reasoning path becomes longer.
"""

# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------
REGIONS = [
    "U.K.",
    "U.S.",
    "Netherlands & Canada",
    "Germany",
    "France",
]

YEARS = list(range(2014, 2021))  # 2014-2020 inclusive

PLAN_TYPES = {
    "DC": "Defined Contribution Savings Plan",
    "DB": "Defined Benefit Pension Plan",
    "PR": "Post-retirement Health & Welfare Plan",
}

# Expenses (in millions) that matter for the final answer – everything else
# will be random noise.
GROUND_TRUTH_EXPENSES = {
    ("U.K.", 2016, "DC"): 43.0,
    ("U.K.", 2017, "DC"): 43.0,
    ("U.K.", 2018, "DC"): 45.0,
}


def build_database(db_path: Path):
    # Ensure the directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop previous schema (if any)
    cur.executescript(
        """
        DROP TABLE IF EXISTS plan_expenses;
        DROP TABLE IF EXISTS regions;
        DROP TABLE IF EXISTS calendar_years;
        DROP TABLE IF EXISTS plan_types;
        """
    )

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE regions (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE calendar_years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_expenses (
            region_id     INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            plan_type_id  INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            currency      TEXT    NOT NULL DEFAULT 'USD',
            PRIMARY KEY (region_id, year_id, plan_type_id),
            FOREIGN KEY (region_id)    REFERENCES regions(id),
            FOREIGN KEY (year_id)      REFERENCES calendar_years(id),
            FOREIGN KEY (plan_type_id) REFERENCES plan_types(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO regions(name) VALUES (?)", [(r,) for r in REGIONS])
    cur.executemany("INSERT INTO calendar_years(year) VALUES (?)", [(y,) for y in YEARS])
    cur.executemany(
        "INSERT INTO plan_types(code, description) VALUES (?, ?)",
        [(code, desc) for code, desc in PLAN_TYPES.items()],
    )

    # Convenience look-ups
    cur.execute("SELECT id, name FROM regions")
    REGION_ID = {name: rid for rid, name in cur.fetchall()}

    cur.execute("SELECT id, year FROM calendar_years")
    YEAR_ID = {year: yid for yid, year in cur.fetchall()}

    cur.execute("SELECT id, code FROM plan_types")
    PLAN_ID = {code: pid for pid, code in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert fact data – ground truth first so we control exact values
    # ------------------------------------------------------------------
    facts = []
    for (region, yr, code), amount in GROUND_TRUTH_EXPENSES.items():
        facts.append((REGION_ID[region], YEAR_ID[yr], PLAN_ID[code], amount))

    # Now sprinkle distracting data – random numbers for all other
    # (region, year, plan_type) combinations (excluding the ones above)
    for region in REGIONS:
        for yr in YEARS:
            for code in PLAN_TYPES.keys():
                key = (region, yr, code)
                if key in GROUND_TRUTH_EXPENSES:
                    continue  # already added
                # Generate a semi-realistic but irrelevant amount
                amount = round(random.uniform(20.0, 200.0), 2)
                facts.append((REGION_ID[region], YEAR_ID[yr], PLAN_ID[code], amount))

    cur.executemany(
        """
        INSERT INTO plan_expenses(region_id, year_id, plan_type_id, amount)
        VALUES (?, ?, ?, ?)
        """,
        facts,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
