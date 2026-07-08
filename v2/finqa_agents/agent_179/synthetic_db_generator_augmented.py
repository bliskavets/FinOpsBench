import argparse
import os
import random
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# Augmented synthetic database generator
# ---------------------------------------------------------------------------
# The goal is to create a more sophisticated schema in which the information
# required to compute the annual compensation expense is scattered across
# several tables.  Additional distracting rows are inserted so that an agent
# must use the appropriate tools (exposed later) and filter on both year and
# grant category to succeed.
# ---------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

SCHEMA_SQL = """
-- Master table that lists every grant made by the company.
CREATE TABLE IF NOT EXISTS grants (
    grant_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    grant_year      INTEGER  NOT NULL,
    grant_type_id   INTEGER  NOT NULL,
    fair_value_mil  REAL     NOT NULL,
    FOREIGN KEY (grant_type_id) REFERENCES grant_types(type_id)
);

-- Detailed vesting information.  Split out of the main grants table to force
-- a join.
CREATE TABLE IF NOT EXISTS vesting_terms (
    vest_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    grant_id    INTEGER NOT NULL,
    low_years   INTEGER NOT NULL,
    high_years  INTEGER NOT NULL,
    FOREIGN KEY (grant_id) REFERENCES grants(grant_id)
);

-- Lookup table that maps type IDs to human-readable names.
CREATE TABLE IF NOT EXISTS grant_types (
    type_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    type_name   TEXT UNIQUE NOT NULL,
    description TEXT
);
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def seed_rng():
    """Seed the RNG for reproducibility."""
    random.seed(42 + int(datetime.utcnow().timestamp()) // (60 * 60))  # change about hourly


def insert_grant_type(cur, name: str, description: str = None) -> int:
    cur.execute("INSERT OR IGNORE INTO grant_types (type_name, description) VALUES (?, ?);", (name, description))
    cur.execute("SELECT type_id FROM grant_types WHERE type_name = ?;", (name,))
    return cur.fetchone()[0]


def add_grant(cur, year: int, type_id: int, fair_value: float, low: int, high: int):
    """Insert into grants & vesting_terms and return grant_id."""
    cur.execute(
        "INSERT INTO grants (grant_year, grant_type_id, fair_value_mil) VALUES (?, ?, ?);",
        (year, type_id, fair_value),
    )
    grant_id = cur.lastrowid
    cur.execute(
        "INSERT INTO vesting_terms (grant_id, low_years, high_years) VALUES (?, ?, ?);",
        (grant_id, low, high),
    )
    return grant_id


# ---------------------------------------------------------------------------
# Core – build database
# ---------------------------------------------------------------------------

def build_augmented_db(output_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Generate schema
    cur.executescript(SCHEMA_SQL)

    # ---------------------------------------------------------------------
    # Populate lookup table (grant_types)
    # ---------------------------------------------------------------------
    type_ids = {}
    type_ids["restricted_stock_and_rsu"] = insert_grant_type(cur, "restricted_stock_and_rsu", "Restricted stock awards and RSUs")
    # Additional, distracting grant categories
    for name in [
        "performance_shares",
        "stock_options",
        "cash_bonus",
        "phantom_shares",
        "espp_purchase_discount",
    ]:
        type_ids[name] = insert_grant_type(cur, name, f"Synthetic description for {name.replace('_', ' ')}")

    # ---------------------------------------------------------------------
    # Insert the critical row needed for answering the question.
    # ---------------------------------------------------------------------
    add_grant(
        cur,
        year=2017,
        type_id=type_ids["restricted_stock_and_rsu"],
        fair_value=58.7,
        low=2,
        high=4,
    )

    # ---------------------------------------------------------------------
    # Insert distracting rows (different years, different grant categories)
    # ---------------------------------------------------------------------
    seed_rng()
    years = [2015, 2016, 2017, 2018, 2019]
    for _ in range(40):
        year = random.choice(years)
        grant_type = random.choice(list(type_ids.keys()))
        # Make sure we do not duplicate the *exact* target combo
        if year == 2017 and grant_type == "restricted_stock_and_rsu":
            continue
        fair_value = round(random.uniform(5, 120), 1)  # random fair value in millions
        low = random.randint(1, 3)
        high = random.randint(low + 1, 6)
        add_grant(cur, year, type_ids[grant_type], fair_value, low, high)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with multiple tables and distractor rows.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Where to write the SQLite DB file.")
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()