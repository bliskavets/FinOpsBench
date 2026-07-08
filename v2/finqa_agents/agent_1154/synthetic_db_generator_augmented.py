import argparse
import sqlite3
import os
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* finance-oriented SQLite database that contains all of the
information from the initial version **plus** a number of distracting tables
and rows so that retrieving the correct answer requires navigating a small
hierarchy (category –> component –> yearly amount).

Schema (only the objects that are really needed by the tools in tools_augmented
are documented in detail – everything else is purely noise for the agent).

• categories(id PK, name UNIQUE)
      High-level regulatory liability buckets (e.g. "removal costs recovered …").

• components(id PK, category_id FK → categories.id, name)
      A category can be broken down into multiple components.  For the target
      question we split "removal costs recovered through rates" into TWO
      components so that the aggregated figure must be *computed* and cannot be
      obtained with a single SELECT.

• component_amounts(year, component_id FK → components.id, amount, PK(year,component_id))
      Yearly dollar amounts for every component.

• totals(year, total_type, amount,  PK(year,total_type))
      Holds pre-aggregated high-level totals such as "total regulatory liabilities".

Additionally, two purely decorative tables (regulatory_events & commentary)
are created and filled with dummy data to mislead brittle strategies that
blindly enumerate the schema.
"""

###############################################################################
# ------------------------------  CONSTANTS  -------------------------------- #
###############################################################################

DB_PATH_DEFAULT = "synthetic_finance.db"
RND = random.Random(42)  # deterministic filler data

###############################################################################
# ------------------------------  SCHEMA  ----------------------------------- #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Core tables
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS component_amounts (
            year INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, component_id),
            FOREIGN KEY (component_id) REFERENCES components(id)
        );

        CREATE TABLE IF NOT EXISTS totals (
            year INTEGER NOT NULL,
            total_type TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, total_type)
        );
        """
    )

    # Two distracting tables that will never be used by the golden plan.
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS regulatory_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date TEXT NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS commentary (
            comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            author TEXT,
            created_at TEXT,
            body TEXT
        );
        """
    )

    conn.commit()

###############################################################################
# -----------------------------  DATA  -------------------------------------- #
###############################################################################

def insert_category(cur, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO categories(name) VALUES(?)", (name,))
    cur.execute("SELECT id FROM categories WHERE name = ?", (name,))
    return cur.fetchone()[0]


def insert_component(cur, category_id: int, name: str) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO components(category_id, name) VALUES(?,?)",
        (category_id, name),
    )
    cur.execute(
        "SELECT id FROM components WHERE category_id = ? AND name = ?",
        (category_id, name),
    )
    return cur.fetchone()[0]


def populate_core_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    ###############
    # Categories  #
    ###############
    cat_removal   = insert_category(cur, "removal costs recovered through rates")
    cat_pension   = insert_category(cur, "pension and other postretirement benefit balancing accounts")
    cat_other     = insert_category(cur, "other")
    cat_total     = insert_category(cur, "total regulatory liabilities")  # not used directly

    # Extra noise categories
    noise_categories = [
        "environmental remediation", "capital expenditures reserve",
        "low income subsidy balancing", "storm recovery costs",
    ]
    for name in noise_categories:
        insert_category(cur, name)

    ################
    # Components   #
    ################
    # Split the focal category into TWO separate components.
    comp_gen_removal = insert_component(cur, cat_removal, "generation assets removal")
    comp_dist_removal = insert_component(cur, cat_removal, "distribution assets removal")

    # Single-component categories (straight mapping)
    comp_pension = insert_component(cur, cat_pension, "pension balancing component")
    comp_other   = insert_component(cur, cat_other, "misc other component")

    # Noise components
    for cat_id in (cat_pension, cat_other):
        for yr in range(2010, 2021):
            insert_component(cur, cat_id, f"noise_subcomponent_{yr}")

    ############################
    # Component-level amounts  #
    ############################
    component_amount_rows = []

    # 2015 – numbers that MATTER for the question
    component_amount_rows.extend([
        (2015, comp_gen_removal, 200.0),
        (2015, comp_dist_removal, 111.0),  # sum = 311
        (2015, comp_pension, 59.0),
        (2015, comp_other, 32.0),
    ])

    # 2014 (for completeness)
    component_amount_rows.extend([
        (2014, comp_gen_removal, 190.0),
        (2014, comp_dist_removal, 111.0),  # sum = 301
        (2014, comp_pension, 54.0),
        (2014, comp_other, 37.0),
    ])

    # Fill *irrelevant* years 2010-2020 with random looking numbers
    all_components = [comp_gen_removal, comp_dist_removal, comp_pension, comp_other]
    for yr in range(2010, 2021):
        if yr in (2014, 2015):
            continue  # already handled
        for comp_id in all_components:
            amount = RND.uniform(10, 350)
            component_amount_rows.append((yr, comp_id, round(amount, 2)))

    cur.executemany(
        "INSERT OR REPLACE INTO component_amounts(year, component_id, amount) VALUES(?,?,?)",
        component_amount_rows,
    )

    ########################
    # Pre-aggregated totals#
    ########################
    total_rows = [
        (2015, "total regulatory liabilities", 402.0),
        (2014, "total regulatory liabilities", 392.0),
    ]

    # Irrelevant totals for other years / types
    for yr in range(2010, 2021):
        if (yr, "total regulatory liabilities") in [(r[0], r[1]) for r in total_rows]:
            continue
        tot_val = RND.uniform(200, 600)
        total_rows.append((yr, "total regulatory liabilities", round(tot_val, 2)))
        # add extra confusing type
        total_rows.append((yr, "operating expenses", round(RND.uniform(100, 500), 2)))

    cur.executemany(
        "INSERT OR REPLACE INTO totals(year, total_type, amount) VALUES(?,?,?)",
        total_rows,
    )

    ###################################################
    # Distraction tables with meaningless information #
    ###################################################
    today = datetime.utcnow().strftime("%Y-%m-%d")
    cur.executemany(
        "INSERT INTO regulatory_events(event_date, description) VALUES (?, ?)",
        [(today, f"Dummy event #{i}") for i in range(1, 21)],
    )

    cur.executemany(
        "INSERT INTO commentary(author, created_at, body) VALUES(?,?,?)",
        [(f"user{i}", today, "Lorem ipsum dolor sit amet.") for i in range(1, 31)],
    )

    conn.commit()

###############################################################################
# ---------------------------  ENTRY POINT  --------------------------------- #
###############################################################################

def main(db_path: str) -> None:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_PATH_DEFAULT,
        help="File path where the SQLite DB should be created.",
    )
    args = parser.parse_args()
    main(args.output)
