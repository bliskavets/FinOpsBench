import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic database generator for the finance environment.

We make the schema substantially richer than in the initial version so that
an agent has to follow a longer reasoning chain to obtain the balances it
needs.  The answer is still fully recoverable, but the amount of irrelevant
information is larger and the structure is deeper.

Schema ---------------------------------------------------------------
1) contracts
      id              INTEGER PRIMARY KEY
      name            TEXT UNIQUE              -- e.g. "interest rate swaps"
      asset_class     TEXT                     -- e.g. "derivative"

2) unit_scales
      unit_code       TEXT PRIMARY KEY         -- "ONES", "THOUSANDS", "MILLIONS"
      multiplier      INTEGER NOT NULL         -- 1, 1_000, 1_000_000

3) balances
      id              INTEGER PRIMARY KEY
      contract_id     INTEGER NOT NULL         -- FK -> contracts(id)
      year            INTEGER NOT NULL         -- 4-digit year, e.g. 2009
      balance_amount  INTEGER NOT NULL         -- raw number stored in *unit_code*
      unit_code       TEXT NOT NULL            -- FK -> unit_scales(unit_code)
      currency_code   TEXT NOT NULL            -- e.g. "USD"

   Composite (contract_id, year) is unique.

4) currencies   (IRRELEVANT FOR THE TASK, extra noise)
      currency_code   TEXT PRIMARY KEY         -- "USD", "EUR" …
      description     TEXT
      symbol          TEXT                     -- "$", "€" …

---------------------------------------------------------------------
The rows that are ACTUALLY relevant for the task are the two balances for
contract "interest rate swaps" for the years 2008 and 2009.  They are stored
in THOUSANDS of USD exactly matching the narrative numbers (13053 & 18874).

Many additional rows are inserted in order to mislead a naïve agent.
"""

# -------------------------------------------------------------------
# Data constants
# -------------------------------------------------------------------
CONTRACTS = [
    ("interest rate swaps", "derivative"),
    ("foreign exchange forwards", "derivative"),
    ("commodity futures", "derivative"),
    ("equity options", "derivative"),
]

UNIT_SCALES = [
    ("ONES", 1),
    ("THOUSANDS", 1_000),
    ("MILLIONS", 1_000_000),
]

CURRENCIES = [
    ("USD", "United States Dollar", "$"),
    ("EUR", "Euro", "€"),
]

# Random helper ------------------------------------------------------

def _seed_random(seed: int = 42):
    random.seed(seed)


def _random_balance(min_val: int, max_val: int) -> int:
    """Return a random integer balance between min_val and max_val (inclusive)."""
    return random.randint(min_val, max_val)

# Generator ----------------------------------------------------------

def generate_db(path: str, seed: int = 42):
    """Create an augmented SQLite database with extra tables and noisy data."""
    # Ensure directory exists
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS balances;
        DROP TABLE IF EXISTS contracts;
        DROP TABLE IF EXISTS unit_scales;
        DROP TABLE IF EXISTS currencies;
        """
    )

    # Create schema
    cur.executescript(
        """
        CREATE TABLE contracts (
            id           INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            asset_class  TEXT NOT NULL
        );

        CREATE TABLE unit_scales (
            unit_code  TEXT PRIMARY KEY,
            multiplier INTEGER NOT NULL
        );

        CREATE TABLE currencies (
            currency_code TEXT PRIMARY KEY,
            description   TEXT,
            symbol        TEXT
        );

        CREATE TABLE balances (
            id             INTEGER PRIMARY KEY,
            contract_id    INTEGER NOT NULL REFERENCES contracts(id),
            year           INTEGER NOT NULL,
            balance_amount INTEGER NOT NULL,
            unit_code      TEXT NOT NULL REFERENCES unit_scales(unit_code),
            currency_code  TEXT NOT NULL REFERENCES currencies(currency_code),
            UNIQUE (contract_id, year)
        );
        """
    )

    # Populate unit scales
    cur.executemany("INSERT INTO unit_scales (unit_code, multiplier) VALUES (?, ?);", UNIT_SCALES)

    # Populate currencies
    cur.executemany("INSERT INTO currencies (currency_code, description, symbol) VALUES (?, ?, ?);", CURRENCIES)

    # Populate contracts
    cur.executemany("INSERT INTO contracts (name, asset_class) VALUES (?, ?);", CONTRACTS)

    # Fetch contract IDs for later use
    cur.execute("SELECT id, name FROM contracts;")
    contract_map = {name: cid for cid, name in cur.fetchall()}

    # Seed RNG for reproducible noise data
    _seed_random(seed)

    # Insert noisy balances for all contracts and years 2007-2010
    for contract_name in CONTRACTS:
        name = contract_name[0]
        cid = contract_map[name]
        for yr in (2007, 2008, 2009, 2010):
            # Skip the two specific rows for interest rate swaps – we'll add them later with real numbers
            if name == "interest rate swaps" and yr in (2008, 2009):
                continue
            amt = _random_balance(5_000, 30_000)  # thousands
            cur.execute(
                """
                INSERT INTO balances (contract_id, year, balance_amount, unit_code, currency_code)
                VALUES (?, ?, ?, ?, ?);
                """,
                (cid, yr, amt, "THOUSANDS", "USD"),
            )

    # Insert the TRUE data points for interest rate swaps
    true_rows = [
        (contract_map["interest rate swaps"], 2008, 18874, "THOUSANDS", "USD"),
        (contract_map["interest rate swaps"], 2009, 13053, "THOUSANDS", "USD"),
    ]
    cur.executemany(
        """
        INSERT INTO balances (contract_id, year, balance_amount, unit_code, currency_code)
        VALUES (?, ?, ?, ?, ?);
        """,
        true_rows,
    )

    conn.commit()
    conn.close()

# -------------------------------------------------------------------
# CLI Entrypoint
# -------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for generating noisy data (default: 42)",
    )
    args = parser.parse_args()

    generate_db(args.output, args.seed)


if __name__ == "__main__":
    main()
