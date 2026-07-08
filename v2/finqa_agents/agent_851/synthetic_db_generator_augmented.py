import argparse
import sqlite3
import os
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a MORE ELABORATE version of the synthetic SQLite database
needed to answer the question:

    "What is the unrealized gain (in millions) on the hedges of long-term debt for 2006?"

Compared with the minimal database, the augmented version introduces several
new tables, aliases, and many additional (distractor) rows so that an agent
has to take multiple hops to arrive at the correct numbers.

Schema (augmented)
==================
1. instruments
   • instrument_id   INTEGER  PRIMARY KEY
   • name            TEXT     – canonical description (e.g. "long-term debt including current portion")

2. instrument_aliases
   • alias           TEXT
   • instrument_id   INTEGER  – FK → instruments.instrument_id

   (Rationale: forces the agent to first resolve a human-level keyword to the
   canonical instrument id.)

3. debt_carrying_amounts
   • instrument_id   INTEGER
   • year            INTEGER
   • amount          REAL     – carrying amount (in millions)
   PRIMARY KEY (instrument_id, year)

4. debt_fair_values
   • instrument_id   INTEGER
   • year            INTEGER
   • fair_value      REAL     – fair value (in millions)
   PRIMARY KEY (instrument_id, year)

5. derivative_contracts  [distractor]
   • contract_id     INTEGER PRIMARY KEY
   • instrument_id   INTEGER
   • type            TEXT     – e.g. "swap", "option"
   • notional        REAL
   • start_year      INTEGER
   • end_year        INTEGER
   • status          TEXT

Only tables (1)-(4) are strictly needed, but table (5) acts as extra noise.

Data inserted
=============
• Canonical instrument “long-term debt including current portion” gets
  instrument_id = 1  (plus two common aliases: "long-term debt" and "lt debt").
  For this instrument we insert the true 2006 carrying and fair value numbers
  (2311.6 and 2314.1, respectively) along with 2005 values and some fake years.

• Several other instruments (short-term debt, convertible notes, etc.) are
  added with randomised values for multiple years to act as decoys.

Execution
---------
    python synthetic_db_generator_augmented.py --output synthetic_finance.db

If the file already exists it will be **overwritten** so that successive runs
produce the same deterministic dataset (thanks to the fixed random seed).
"""

RANDOM_SEED = 42  # ensures reproducible dummy numbers

def create_connection(path: str):
    if os.path.exists(path):
        os.remove(path)  # start fresh
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE instruments(
            instrument_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE instrument_aliases(
            alias         TEXT UNIQUE NOT NULL,
            instrument_id INTEGER NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );

        CREATE TABLE debt_carrying_amounts(
            instrument_id INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            PRIMARY KEY (instrument_id, year),
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );

        CREATE TABLE debt_fair_values(
            instrument_id INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            fair_value    REAL    NOT NULL,
            PRIMARY KEY (instrument_id, year),
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );

        /* a noisy table that is NOT needed to solve the task */
        CREATE TABLE derivative_contracts(
            contract_id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER,
            type TEXT,
            notional REAL,
            start_year INTEGER,
            end_year INTEGER,
            status TEXT,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );
        """
    )
    conn.commit()


def insert_core_data(conn: sqlite3.Connection):
    random.seed(RANDOM_SEED)
    cur = conn.cursor()

    # ------------- Canonical instrument relevant to the answer ----------------
    long_term_name = "long-term debt including current portion"
    cur.execute(
        "INSERT INTO instruments(name) VALUES (?);",
        (long_term_name,),
    )
    long_term_id = cur.lastrowid  # should be 1

    # Aliases
    cur.executemany(
        "INSERT INTO instrument_aliases(alias, instrument_id) VALUES (?, ?);",
        [
            ("long-term debt", long_term_id),
            ("lt debt", long_term_id),
        ],
    )

    # Carrying & fair values (true values + some extra years)
    long_term_amounts = {
        2004: (2000.0, 2010.0),  # (carrying, fair)
        2005: (1482.9, 1496.6),
        2006: (2311.6, 2314.1),  # the year of interest
        2007: (2400.0, 2398.0),
    }

    for year, (carry_amt, fair_val) in long_term_amounts.items():
        cur.execute(
            "INSERT INTO debt_carrying_amounts(instrument_id, year, amount) VALUES (?,?,?);",
            (long_term_id, year, carry_amt),
        )
        cur.execute(
            "INSERT INTO debt_fair_values(instrument_id, year, fair_value) VALUES (?,?,?);",
            (long_term_id, year, fair_val),
        )

    # ------------- Additional dummy instruments to increase complexity ---------
    extra_instruments = [
        "short-term debt",
        "convertible senior notes",
        "lease liabilities",
        "accounts payable",
    ]

    current_year = datetime.now().year

    for name in extra_instruments:
        cur.execute("INSERT INTO instruments(name) VALUES (?);", (name,))
        inst_id = cur.lastrowid

        # add one alias that slightly overlaps to confuse keyword matching
        alias = name.replace("debt", "dbt") if "debt" in name else name.split()[0]
        cur.execute(
            "INSERT INTO instrument_aliases(alias, instrument_id) VALUES (?,?);",
            (alias, inst_id),
        )

        # populate random values for years 2004-2008
        for year in range(2004, 2009):
            carry = round(random.uniform(100, 2000), 1)
            fair = round(carry + random.uniform(-50, 50), 1)
            cur.execute(
                "INSERT INTO debt_carrying_amounts VALUES (?,?,?);",
                (inst_id, year, carry),
            )
            cur.execute(
                "INSERT INTO debt_fair_values VALUES (?,?,?);",
                (inst_id, year, fair),
            )

        # some derivative contracts as additional noise
        for _ in range(random.randint(1, 3)):
            cur.execute(
                "INSERT INTO derivative_contracts(instrument_id, type, notional, start_year, end_year, status) "
                "VALUES (?,?,?,?,?,?);",
                (
                    inst_id,
                    random.choice(["swap", "option", "forward"]),
                    round(random.uniform(50, 500), 1),
                    random.randint(2004, 2006),
                    random.randint(2007, 2010),
                    random.choice(["active", "terminated"]),
                ),
            )

    conn.commit()


def generate_db(path: str):
    conn = create_connection(path)
    try:
        create_schema(conn)
        insert_core_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Augmented synthetic finance DB created at {args.output}")


if __name__ == "__main__":
    main()
