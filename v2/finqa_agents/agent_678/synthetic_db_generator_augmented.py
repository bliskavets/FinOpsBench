import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite schema that models long-term-debt maturities at the
instrument level.  The path to the final answer now requires:
    1. identify the numeric ID of the entity "Citigroup Parent Company";
    2. find all debt instruments issued by that entity;
    3. aggregate their individual maturity values for 2010 and 2011;
    4. the agent/tools will then calculate the percent change.

Additional noise tables / rows are included so that a naïve enumeration of
rows may mislead an agent.  None of these extra data influence the final
answer but significantly enlarge the search space.
"""

######################################################################
#                            SCHEMA DESIGN                           #
######################################################################
# 1. entities
#       id            INTEGER  PK
#       name          TEXT     UNIQUE
#       entity_type   TEXT     (e.g., "Parent", "Subsidiary")
#
# 2. debt_instruments
#       id              INTEGER PK
#       entity_id       INTEGER  REFERENCES entities(id)
#       instrument_name TEXT
#       instrument_type TEXT     (e.g., "Fixed", "Floating", etc.)
#       currency        TEXT     ISO currency code, always "USD" here
#
# 3. instrument_maturities
#       id              INTEGER PK
#       instrument_id   INTEGER  REFERENCES debt_instruments(id)
#       year            INTEGER
#       amount_millions INTEGER  Nominal amount due that calendar year
######################################################################

PARENT_2010_TOTAL = 18_030  # in millions USD
PARENT_2011_TOTAL = 20_435  # in millions USD


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- keep the generator simple

        CREATE TABLE IF NOT EXISTS entities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL,
            entity_type   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS debt_instruments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id       INTEGER NOT NULL,
            instrument_name TEXT NOT NULL,
            instrument_type TEXT NOT NULL,
            currency        TEXT NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );

        CREATE TABLE IF NOT EXISTS instrument_maturities (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id   INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES debt_instruments(id)
        );
        """
    )
    conn.commit()


######################################################################
#                        SYNTHETIC DATA BUILDER                      #
######################################################################


def insert_entities(conn: sqlite3.Connection) -> dict:
    """Insert a handful of entities and return a mapping name -> id."""
    entities = [
        ("Citigroup Parent Company", "Parent"),
        ("Other Citigroup Subsidiaries", "Subsidiary"),
        ("Citigroup Global Markets Holdings Inc.", "Subsidiary"),
        ("Citigroup Funding Inc.", "Subsidiary"),
        ("Random Financial Corp.", "Competitor"),  # noise
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO entities (name, entity_type) VALUES (?, ?);", entities)
    conn.commit()

    cur.execute("SELECT id, name FROM entities;")
    return {name: _id for _id, name in cur.fetchall()}


def insert_debt_instruments(conn: sqlite3.Connection, entity_ids: dict) -> dict:
    """Create several instruments per entity and return mapping instrument key -> id."""
    cur = conn.cursor()

    instrument_rows = []

    # --- Citigroup Parent Company (relevant for the answer) ---
    instrument_rows.extend(
        [
            (entity_ids["Citigroup Parent Company"], "Citi Parent Fixed-Rate Notes", "Fixed", "USD"),
            (entity_ids["Citigroup Parent Company"], "Citi Parent Floating-Rate Notes", "Floating", "USD"),
        ]
    )

    # --- Some extra irrelevant instruments for noise
    instrument_rows.extend(
        [
            (entity_ids["Other Citigroup Subsidiaries"], "Subsidiary Bond Series A", "Fixed", "USD"),
            (entity_ids["Citigroup Global Markets Holdings Inc."], "CGMHI Senior Notes", "Fixed", "USD"),
            (entity_ids["Citigroup Funding Inc."], "Funding Inc. FRNs", "Floating", "USD"),
            (entity_ids["Random Financial Corp."], "RFC Callable Notes", "Fixed", "USD"),
        ]
    )

    cur.executemany(
        """
        INSERT INTO debt_instruments (entity_id, instrument_name, instrument_type, currency)
        VALUES (?, ?, ?, ?);
        """,
        instrument_rows,
    )
    conn.commit()

    # Return a simple mapping instrument_name -> id for convenience
    cur.execute("SELECT id, instrument_name FROM debt_instruments;")
    return {name: _id for _id, name in cur.fetchall()}


def _random_noise_amount() -> int:
    """Generate a pseudo-realistic random amount for distracting rows."""
    return random.randint(100, 30_000)


def insert_instrument_maturities(conn: sqlite3.Connection, instrument_ids: dict) -> None:
    cur = conn.cursor()

    # ---- Relevant data (two instruments sum to target totals) ----
    parent_fixed_id = instrument_ids["Citi Parent Fixed-Rate Notes"]
    parent_float_id = instrument_ids["Citi Parent Floating-Rate Notes"]

    # Split totals across the two instruments (arbitrary but deterministic numbers)
    fixed_2010 = 10_000
    float_2010 = PARENT_2010_TOTAL - fixed_2010  # 8,030

    fixed_2011 = 12_000
    float_2011 = PARENT_2011_TOTAL - fixed_2011  # 8,435

    relevant_rows = [
        (parent_fixed_id, 2010, fixed_2010),
        (parent_float_id, 2010, float_2010),
        (parent_fixed_id, 2011, fixed_2011),
        (parent_float_id, 2011, float_2011),
    ]

    # ---- Add extra maturity values for other years / entities ----
    noise_rows = []
    years = [2009, 2010, 2011, 2012, 2013, 2014]
    for instr_name, instr_id in instrument_ids.items():
        # Skip the rows we just created for the parent company (avoid duplicates)
        if instr_id in (parent_fixed_id, parent_float_id):
            continue
        for yr in years:
            noise_rows.append((instr_id, yr, _random_noise_amount()))

    cur.executemany(
        "INSERT INTO instrument_maturities (instrument_id, year, amount_millions) VALUES (?, ?, ?);",
        relevant_rows + noise_rows,
    )
    conn.commit()


######################################################################
#                                MAIN                                #
######################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.expanduser().parent.mkdir(parents=True, exist_ok=True)

    # (Re)create database file from scratch
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        entity_ids = insert_entities(conn)
        instrument_ids = insert_debt_instruments(conn, entity_ids)
        insert_instrument_maturities(conn, instrument_ids)
        print(f"Augmented synthetic DB successfully written to {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
