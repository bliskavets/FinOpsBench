import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This script creates a *richer* SQLite database than the minimal one used in the
basic environment.  The additional complexity is introduced via:

1. A normalised schema (separate "components", "financials", and
   "summary_totals" tables) so that answering the original question now requires
   joining tables instead of reading a single row.
2. Additional statement types (e.g. "interest_expense", "other_nonoperating")
   and extra, irrelevant years (2011–2015) to provide potential distractors.
3. Randomised filler figures for those distractors so they look realistic yet
   do *not* affect the ground-truth answer.

The *essential* facts needed to compute the answer remain encoded exactly:
  • Year 2013, statement_type = "reorganization_items", component
    "labor-related deemed claim"  →  1733 (millions)
  • Year 2013, statement_type = "reorganization_items", *summary total*        →  2640 (millions)
"""

################################################################################
# Schema helpers
################################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        -- Lookup for component names
        CREATE TABLE IF NOT EXISTS components (
            component_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            component_name TEXT NOT NULL UNIQUE
        );

        -- Granular financial line items (normalised)
        CREATE TABLE IF NOT EXISTS financials (
            year            INTEGER NOT NULL,
            statement_type  TEXT    NOT NULL,
            component_id    INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            FOREIGN KEY(component_id) REFERENCES components(component_id)
        );

        -- Pre-computed statement totals to avoid the need for SUM()
        CREATE TABLE IF NOT EXISTS summary_totals (
            year            INTEGER NOT NULL,
            statement_type  TEXT    NOT NULL,
            total_millions  REAL    NOT NULL,
            PRIMARY KEY (year, statement_type)
        );
        """
    )
    conn.commit()

################################################################################
# Data population helpers
################################################################################

CORE_COMPONENTS = [
    "labor-related deemed claim",
    "aircraft and facility financing renegotiations and rejections",
    "fair value of conversion discount",
    "professional fees",
    "other",
]

DISTRACTOR_COMPONENTS = [
    "interest accrued on secured notes",
    "early debt extinguishment charges",
    "foreign currency losses",
    "cash interest charges",
]

def _insert_components(conn: sqlite3.Connection) -> dict:
    """Insert components and return mapping name → id."""

    all_components = CORE_COMPONENTS + DISTRACTOR_COMPONENTS
    cur = conn.cursor()
    for name in all_components:
        cur.execute(
            "INSERT OR IGNORE INTO components (component_name) VALUES (?)",
            (name,)
        )
    conn.commit()

    # Build mapping
    cur.execute("SELECT component_id, component_name FROM components")
    return {name: cid for cid, name in cur.fetchall()}


def _populate_reorganisation_items_2013(conn: sqlite3.Connection, comp_map: dict):
    """Insert the *truth* rows that the question relies on."""
    rows = [
        (2013, "reorganization_items", comp_map["labor-related deemed claim"], 1733.0),
        (2013, "reorganization_items", comp_map["aircraft and facility financing renegotiations and rejections"], 320.0),
        (2013, "reorganization_items", comp_map["fair value of conversion discount"], 218.0),
        (2013, "reorganization_items", comp_map["professional fees"], 199.0),
        (2013, "reorganization_items", comp_map["other"], 170.0),
    ]
    conn.executemany(
        "INSERT INTO financials (year, statement_type, component_id, amount_millions) VALUES (?,?,?,?)",
        rows,
    )

    # Corresponding summary total
    conn.execute(
        "INSERT INTO summary_totals (year, statement_type, total_millions) VALUES (?,?,?)",
        (2013, "reorganization_items", 2640.0),
    )
    conn.commit()


def _random_distractor_amount():
    """Return a plausible random number in *millions*."""
    return round(random.uniform(50.0, 2500.0), 1)


def _populate_distractors(conn: sqlite3.Connection, comp_map: dict):
    """Fill the DB with extra years, statements and components to mislead agents."""
    years = [2011, 2012, 2014, 2015]
    statement_types = [
        "reorganization_items",
        "interest_expense",
        "other_nonoperating",
    ]

    cur = conn.cursor()
    for year in years:
        for st in statement_types:
            # Decide components applicable for each statement
            component_pool = CORE_COMPONENTS + DISTRACTOR_COMPONENTS
            random.shuffle(component_pool)
            selected = component_pool[:random.randint(3, 6)]
            total = 0.0
            for comp_name in selected:
                amount = _random_distractor_amount()
                total += amount
                cur.execute(
                    "INSERT INTO financials (year, statement_type, component_id, amount_millions) VALUES (?,?,?,?)",
                    (year, st, comp_map[comp_name], amount),
                )
            # summary total for the statement/year
            cur.execute(
                "INSERT INTO summary_totals (year, statement_type, total_millions) VALUES (?,?,?)",
                (year, st, round(total, 1)),
            )
    conn.commit()

################################################################################
# Main
################################################################################

def populate_data(conn: sqlite3.Connection) -> None:
    comp_map = _insert_components(conn)
    _populate_reorganisation_items_2013(conn, comp_map)
    _populate_distractors(conn, comp_map)


def main(db_path: str):
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--db_path", help="Destination path for the SQLite DB")
    group.add_argument("--output", help="Alias for --db_path")
    args = parser.parse_args()

    destination = args.db_path or args.output
    main(destination)
