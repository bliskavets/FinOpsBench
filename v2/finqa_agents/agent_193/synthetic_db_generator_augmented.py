import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
Augmented Synthetic Finance Database Generator
----------------------------------------------
Compared with the minimal generator, this script produces a *richer* schema that
splits the information necessary to answer the question across several tables
and adds a significant amount of distracting data.  The correct information is
still present but is now one (or more) hops further away.

SCHEMA (*/ = information required for the answer*)

1. capital_plans* (id INTEGER PRIMARY KEY, year INTEGER, description TEXT)
2. budget_categories* (id INTEGER PRIMARY KEY, name TEXT UNIQUE)
3. allocations* (id INTEGER PRIMARY KEY,
                 plan_id INTEGER,
                 category_id INTEGER,
                 amount REAL,
                 unit TEXT,          -- 'billion' or 'million'
                 FOREIGN KEY(plan_id) REFERENCES capital_plans(id),
                 FOREIGN KEY(category_id) REFERENCES budget_categories(id))
4. audit_trail (id INTEGER PRIMARY KEY,
                allocation_id INTEGER,
                changed_at TEXT,
                old_amount REAL,
                new_amount REAL,
                user TEXT)            -- purely distracting bookkeeping

Only *allocations* holds monetary values.  To obtain the 2015 PTC amount the
agent must:
    year  -> plan_id   -> category_id ("ptc") -> amount/unit
Likewise for the total.

Extra years & categories are inserted to increase noise.  Amounts for those
rows are randomly generated (but plausible looking) so that simple heuristics
such as “pick the first row” will be brittle.
"""

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def create_tables(cur):
    """Create the schema."""
    cur.executescript(
        """
        CREATE TABLE capital_plans (
            id          INTEGER PRIMARY KEY,
            year        INTEGER NOT NULL,
            description TEXT
        );

        CREATE TABLE budget_categories (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE allocations (
            id           INTEGER PRIMARY KEY,
            plan_id      INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            amount       REAL NOT NULL,
            unit         TEXT CHECK(unit IN ('billion','million')) NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES capital_plans(id),
            FOREIGN KEY(category_id) REFERENCES budget_categories(id)
        );

        -- A distraction table that will never be needed for the answer.
        CREATE TABLE audit_trail (
            id            INTEGER PRIMARY KEY,
            allocation_id INTEGER,
            changed_at    TEXT,
            old_amount    REAL,
            new_amount    REAL,
            user          TEXT,
            FOREIGN KEY(allocation_id) REFERENCES allocations(id)
        );
        """
    )


def seed_reference_data(cur):
    """Populate budget_categories with a reusable catalogue."""
    categories = [
        "total",
        "ptc",
        "infrastructure",
        "rolling_stock",
        "environment",
        "research",
        "it_upgrades",
        "real_estate",
    ]
    cur.executemany("INSERT INTO budget_categories(name) VALUES (?);", [(c,) for c in categories])


# ---------------------------------------------------------------------------
# Core seeding logic
# ---------------------------------------------------------------------------

# Exact figures that matter for the question
_TRUE_TOTAL_2015_BILLIONS = 4.3
_TRUE_PTC_2015_MILLIONS = 450.0

# Other (noise) years and categories — randomly generated but stable thanks to
# a fixed seed so that unit tests are deterministic.
RND_SEED = 42
random.seed(RND_SEED)


def random_amount(unit: str) -> float:
    """Return a pseudo-random amount consistent with the chosen unit."""
    if unit == "billion":
        return round(random.uniform(3.0, 6.0), 1)
    else:  # million
        return round(random.uniform(100.0, 600.0), 1)


def insert_plan(cur, year: int, total_bil: float, ptc_mil: float):
    """Helper to insert one capital plan together with its allocations."""
    # 1. capital_plans
    cur.execute(
        "INSERT INTO capital_plans(year, description) VALUES (?, ?);",
        (year, f"Capital investment programme for fiscal {year}"),
    )
    plan_id = cur.lastrowid

    # Fetch category IDs (they are unique)
    cur.execute("SELECT id, name FROM budget_categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # 2. Mandatory allocations (total & ptc)
    mandatory_rows = [
        (plan_id, cat_map["total"], total_bil, "billion"),
        (plan_id, cat_map["ptc"], ptc_mil, "million"),
    ]

    # 3. Plus a handful of random allocations for noise
    noise_categories = [c for c in cat_map.keys() if c not in ("total", "ptc")]
    for cat in random.sample(noise_categories, k=3):
        unit = random.choice(["million", "billion"])
        mandatory_rows.append((plan_id, cat_map[cat], random_amount(unit), unit))

    cur.executemany(
        "INSERT INTO allocations(plan_id, category_id, amount, unit) VALUES (?,?,?,?);",
        mandatory_rows,
    )

    # 4. Create artificial audit trail entries as pure distraction
    cur.execute("SELECT id, amount FROM allocations WHERE plan_id = ?;", (plan_id,))
    allocs = cur.fetchall()
    for alloc_id, amount in allocs:
        cur.execute(
            "INSERT INTO audit_trail(allocation_id, changed_at, old_amount, new_amount, user) "
            "VALUES (?, ?, ?, ?, ?);",
            (
                alloc_id,
                datetime.utcnow().isoformat(),
                amount,
                amount,  # no change, just noise
                random.choice(["jsmith", "adoe", "mmiller"]),
            ),
        )


def populate_data(cur):
    """Insert all years (both relevant and noise)."""
    # Years where we control the exact values
    insert_plan(cur, 2014, 4.1, 350.0)
    insert_plan(cur, 2015, _TRUE_TOTAL_2015_BILLIONS, _TRUE_PTC_2015_MILLIONS)

    # Additional noise years
    for year in (2016, 2017, 2018, 2013):
        insert_plan(cur, year, random_amount("billion"), random_amount("million"))


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_database(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_tables(cur)
    seed_reference_data(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
