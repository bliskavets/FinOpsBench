import argparse
import os
import sqlite3
import random

# ---------------------------------------------------------------------------
# Synthetic DB Generator (Augmented version)
# ---------------------------------------------------------------------------
# In the first version of the environment we stored the three numbers needed
# to answer the question in a single flat table.  In this *augmented* version
# we make the schema richer and noisier so that an agent has to perform a few
# SQL-style joins (via the provided tools that will wrap those joins) and also
# to ignore a substantial amount of irrelevant information.
#
# Schema overview (all amounts are expressed in millions):
#     fiscal_years(id, year)
#     balance_categories(id, code, description)  -- e.g. EB = Ending Balance
#     balances(id, fiscal_year_id, category_id, amount)
#     tax_audit_events(id, fiscal_year_id, event_type, impact)  -- distractor
#
# The *only* quantities relevant for the final answer are the rows in
# `balances` whose category code is "EB" and whose fiscal year is one of
# 2008-2010 (inclusive).  Everything else is decorative noise meant to confuse
# overly greedy strategies that try to aggregate across *all* ending balances.
# ---------------------------------------------------------------------------

CORRECT_ENDING_BALANCES = {
    2008: 506.0,
    2009: 971.0,
    2010: 943.0,
}

OTHER_YEARS = list(range(2000, 2008)) + list(range(2011, 2014))

CATEGORY_DEFS = [
    ("BB", "Beginning Balance"),
    ("EB", "Ending Balance"),
    ("INC_PRIOR", "Increase related to prior-year position"),
    ("DEC_PRIOR", "Decrease related to prior-year position"),
    ("INC_CURR", "Increase related to current-year position"),
]

AUDIT_EVENT_TYPES = ["FIELD_AUDIT", "APPEAL_SETTLEMENT", "STATUTE_EXPIRY"]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS balance_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS balances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            amount         REAL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY (category_id)    REFERENCES balance_categories(id)
        );

        -- Completely irrelevant for answering the question but good for noise
        CREATE TABLE IF NOT EXISTS tax_audit_events (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            event_type     TEXT,
            impact         REAL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )
    conn.commit()


def populate_dimension_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert fiscal years (2000-2013 for some breadth)
    years = OTHER_YEARS + list(CORRECT_ENDING_BALANCES.keys())
    years_sorted = sorted(set(years))
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_years(year) VALUES (?);",
        [(y,) for y in years_sorted],
    )

    # Insert balance categories
    cur.executemany(
        "INSERT OR IGNORE INTO balance_categories(code, description) VALUES (?, ?);",
        CATEGORY_DEFS,
    )

    conn.commit()


def _get_id(conn: sqlite3.Connection, table: str, column: str, value):
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{value}' not found in {table}.{column}")
    return row[0]


def populate_balances(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Map helpers
    fiscal_id = lambda yr: _get_id(conn, "fiscal_years", "year", yr)
    cat_id = lambda code: _get_id(conn, "balance_categories", "code", code)

    rows = []

    # First the *correct* ending balances for 2008-2010
    for yr, eb in CORRECT_ENDING_BALANCES.items():
        rows.append((fiscal_id(yr), cat_id("EB"), eb))

    # Populate *other* categories and other years with random numbers
    rng = random.Random(42)  # deterministic randomness
    all_years = OTHER_YEARS + list(CORRECT_ENDING_BALANCES.keys())

    for yr in all_years:
        fy_id = fiscal_id(yr)
        for code, _ in CATEGORY_DEFS:
            # Skip the EB we already inserted for 2008-2010 (avoid duplicates)
            if code == "EB" and yr in CORRECT_ENDING_BALANCES:
                continue
            amount = round(rng.uniform(100, 1200), 1)
            rows.append((fy_id, cat_id(code), amount))

    cur.executemany(
        "INSERT INTO balances(fiscal_year_id, category_id, amount) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def populate_audit_events(conn: sqlite3.Connection):
    rng = random.Random(99)
    cur = conn.cursor()

    fiscal_year_ids = [row[0] for row in cur.execute("SELECT id FROM fiscal_years;").fetchall()]

    rows = []
    for fy_id in fiscal_year_ids:
        for _ in range(rng.randint(1, 3)):
            event = rng.choice(AUDIT_EVENT_TYPES)
            impact = round(rng.uniform(-50, 50), 2)
            rows.append((fy_id, event, impact))

    cur.executemany(
        "INSERT INTO tax_audit_events(fiscal_year_id, event_type, impact) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic_finance.db")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the sqlite DB to create")
    args = parser.parse_args()

    # Remove existing DB to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_dimension_tables(conn)
        populate_balances(conn)
        populate_audit_events(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
