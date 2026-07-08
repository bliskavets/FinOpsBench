import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This is the *augmented* version of the synthetic–finance database generator.
Compared with the minimal database produced by ``synthetic_db_generator.py`` it
adds several layers of indirection and extra (irrelevant) data so that agents
have to reason through a deeper chain of abstractions.

Schema (overview)
=================
1. periods
   id           INTEGER   PK
   label        TEXT      e.g. "2011-2015", "total"
   start_year   INTEGER
   end_year     INTEGER

2. jurisdictions
   code         TEXT      PK  – short identifier such as "FED", "STA", "FOR"
   full_name    TEXT      e.g. "federal", "state", "foreign"

3. nol_carryforwards
   id              INTEGER   PK
   period_id       INTEGER   FK -> periods(id)
   jurisdiction_id TEXT      FK -> jurisdictions(code)
   amount          INTEGER   -- in thousands USD

4. tax_credit_carryforwards   (DECOY, not needed for the answer)
   id           INTEGER   PK
   period_id    INTEGER   FK -> periods(id)
   credit_type  TEXT
   amount       INTEGER

5. glossary                     (DECOY helper table)
   term         TEXT PK
   definition   TEXT

The essential data for the correct answer live in tables (1)–(3); tables (4)
& (5) are purely to add noise.
"""

# ---------------------------------------------------------------------------
# Raw data taken from the markdown table in the scenario
# ---------------------------------------------------------------------------
PERIODS_DATA = [
    # label, start, end
    ("2011-2015", 2011, 2015),
    ("2016-2020", 2016, 2020),
    ("2021-2025", 2021, 2025),
    ("2026-2030", 2026, 2030),
    ("total",      None,  None),  # start/end not applicable
]

# jurisdiction_code, full_name
JURISDICTIONS_DATA = [
    ("FED", "federal"),
    ("STA", "state"),
    ("FOR", "foreign"),
    # Decoy jurisdiction – completely irrelevant
    ("LOC", "local"),
]

# Mapping from (period_label, jurisdiction_full_name) -> amount
REAL_NOL_AMOUNTS = {
    ("2011-2015", "federal"): 2014,
    ("2011-2015", "state")  : 2014,
    ("2011-2015", "foreign"): 503,

    ("2016-2020", "federal"): 2014,
    ("2016-2020", "state")  : 331315,
    ("2016-2020", "foreign"): 5509,

    ("2021-2025", "federal"): 774209,
    ("2021-2025", "state")  : 576780,
    ("2021-2025", "foreign"): 2014,

    ("2026-2030", "federal"): 423398,
    ("2026-2030", "state")  : 279908,
    ("2026-2030", "foreign"): 92412,

    ("total", "federal") : 1197607,
    ("total", "state")   : 1188003,
    ("total", "foreign") : 98424,
}

# Randomly generated decoy amounts for the LOC (local) jurisdiction and for
# unrelated credit types – they have no bearing on the final answer.
random.seed(42)  # deterministic for reproducibility


# ---------------------------------------------------------------------------
# SQL DDL
# ---------------------------------------------------------------------------
DDL_STATEMENTS = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS periods (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    label      TEXT UNIQUE NOT NULL,
    start_year INTEGER,
    end_year   INTEGER
);

CREATE TABLE IF NOT EXISTS jurisdictions (
    code       TEXT PRIMARY KEY,
    full_name  TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS nol_carryforwards (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    period_id        INTEGER NOT NULL,
    jurisdiction_id  TEXT NOT NULL,
    amount           INTEGER NOT NULL,
    FOREIGN KEY (period_id)       REFERENCES periods(id),
    FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(code)
);

-- Completely irrelevant / distracting tables ---------------------------

CREATE TABLE IF NOT EXISTS tax_credit_carryforwards (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    period_id   INTEGER NOT NULL,
    credit_type TEXT NOT NULL,
    amount      INTEGER NOT NULL,
    FOREIGN KEY (period_id) REFERENCES periods(id)
);

CREATE TABLE IF NOT EXISTS glossary (
    term        TEXT PRIMARY KEY,
    definition  TEXT NOT NULL
);
"""

# ---------------------------------------------------------------------------
# Helpers to insert data
# ---------------------------------------------------------------------------

def insert_periods(cursor):
    stmt = "INSERT OR IGNORE INTO periods (label, start_year, end_year) VALUES (?,?,?);"
    for label, start, end in PERIODS_DATA:
        cursor.execute(stmt, (label, start, end))


def insert_jurisdictions(cursor):
    stmt = "INSERT OR IGNORE INTO jurisdictions (code, full_name) VALUES (?,?);"
    for code, name in JURISDICTIONS_DATA:
        cursor.execute(stmt, (code, name))


def fetch_period_id(cursor, label: str) -> int:
    cursor.execute("SELECT id FROM periods WHERE label = ?;", (label,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Period label '{label}' not found in periods table.")
    return row[0]


def fetch_jurisdiction_code(cursor, full_name: str) -> str:
    cursor.execute("SELECT code FROM jurisdictions WHERE full_name = ?;", (full_name,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Jurisdiction '{full_name}' not found in jurisdictions table.")
    return row[0]


def insert_nol_carryforwards(cursor):
    stmt = (
        "INSERT INTO nol_carryforwards (period_id, jurisdiction_id, amount) "
        "VALUES (?,?,?);"
    )

    for (period_label, juris_full), amt in REAL_NOL_AMOUNTS.items():
        period_id = fetch_period_id(cursor, period_label)
        juris_code = fetch_jurisdiction_code(cursor, juris_full)
        cursor.execute(stmt, (period_id, juris_code, amt))

    # Insert random decoy data for LOC jurisdiction (every period has an entry)
    for period_label, *_ in PERIODS_DATA:
        period_id = fetch_period_id(cursor, period_label)
        juris_code = fetch_jurisdiction_code(cursor, "local")
        decoy_amt = random.randint(10_000, 2_000_000)
        cursor.execute(stmt, (period_id, juris_code, decoy_amt))


def insert_tax_credit_carryforwards(cursor):
    credit_types = ["R&D", "Foreign", "Low-income", "Renewable"]
    stmt = (
        "INSERT INTO tax_credit_carryforwards (period_id, credit_type, amount) "
        "VALUES (?,?,?);"
    )
    for period_label, *_ in PERIODS_DATA:
        period_id = fetch_period_id(cursor, period_label)
        for credit in credit_types:
            cursor.execute(stmt, (period_id, credit, random.randint(1_000, 50_000)))


def insert_glossary_terms(cursor):
    terms = [
        ("NOL", "Net Operating Loss – occurs when allowable tax deductions exceed taxable income."),
        ("Carryforward", "Tax provision allowing a company to apply current year's unused deductions to future years."),
        ("Valuation allowance", "Accounting reserve to reduce the carrying amount of a deferred tax asset."),
    ]
    stmt = "INSERT OR IGNORE INTO glossary (term, definition) VALUES (?,?);"
    for term, definition in terms:
        cursor.execute(stmt, (term, definition))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB with extra complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create/overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Build / rebuild the database
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Wipe existing tables (if any) to keep script idempotent
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS nol_carryforwards;
        DROP TABLE IF EXISTS tax_credit_carryforwards;
        DROP TABLE IF EXISTS glossary;
        DROP TABLE IF EXISTS periods;
        DROP TABLE IF EXISTS jurisdictions;
        PRAGMA foreign_keys = ON;
        """
    )

    # Create fresh schema
    cur.executescript(DDL_STATEMENTS)

    # Populate with data
    insert_periods(cur)
    insert_jurisdictions(cur)
    insert_nol_carryforwards(cur)
    insert_tax_credit_carryforwards(cur)
    insert_glossary_terms(cur)

    conn.commit()
    conn.close()

    print(f"Augmented synthetic finance DB generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
