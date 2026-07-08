import argparse
import sqlite3
import random
from pathlib import Path

# -------------------------------------------------------------
# Synthetic Database Generator – AUGMENTED VERSION (Step 5)
# -------------------------------------------------------------
# The goal of this script is to build a richer / noisier SQLite
# database that still contains the information required to answer
# the task:
#     "The 3.95% notional swap was how much of the total notional
#      swap principle?"
#
# Compared with the minimal DB (step-2), we de-normalise the data
# into several tables and add many irrelevant rows intended to
# increase the search-space for an agentic solver.  Only a subset
# of rows correspond to *current* swap positions held in USD –
# those are the ones that must be considered when computing the
# requested percentage.  All misleading rows are either:
#   • inactive (status = "inactive")
#   • held in foreign currency (currency ≠ 'USD')
#   • referring to other instrument types (options, bonds, etc.)
#
# Schema (simplified):
#   interest_rates(id INTEGER PK, rate_percent TEXT UNIQUE)
#   financial_instruments(id INTEGER PK,
#                         name TEXT,
#                         category TEXT,   -- e.g. 'swap', 'bond'
#                         status TEXT)     -- 'active' | 'inactive'
#   swaps(id INTEGER PK,
#         instrument_id INTEGER FK -> financial_instruments(id),
#         rate_id INTEGER FK -> interest_rates(id),
#         term TEXT,
#         carrying_fair TEXT)
#   notional_details(id INTEGER PK,
#                    swap_id INTEGER FK -> swaps(id),
#                    notional_amount INTEGER,
#                    currency TEXT,        -- 'USD', 'EUR', ...
#                    is_current INTEGER)   -- 1 if counts toward total
# -------------------------------------------------------------

RATE_VALUES = ["3.95%", "4.08%", "5.25%", "2.75%", "6.10%", "1.90%"]
CURRENCIES = ["USD", "EUR", "JPY", "GBP"]


def create_connection(db_path: str):
    """Create or open an SQLite database at db_path."""
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS notional_details;
        DROP TABLE IF EXISTS swaps;
        DROP TABLE IF EXISTS financial_instruments;
        DROP TABLE IF EXISTS interest_rates;
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rate_percent TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_instruments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT NOT NULL  -- 'active' | 'inactive'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE swaps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL,
            rate_id INTEGER NOT NULL,
            term TEXT,
            carrying_fair TEXT,
            FOREIGN KEY(instrument_id) REFERENCES financial_instruments(id),
            FOREIGN KEY(rate_id) REFERENCES interest_rates(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE notional_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            swap_id INTEGER NOT NULL,
            notional_amount INTEGER NOT NULL,
            currency TEXT NOT NULL,
            is_current INTEGER NOT NULL,   -- 1 = counts toward totals
            FOREIGN KEY(swap_id) REFERENCES swaps(id)
        )
        """
    )

    conn.commit()


def _insert_interest_rates(conn: sqlite3.Connection) -> dict:
    """Insert interest rates and return mapping rate -> id."""
    cur = conn.cursor()
    mapping = {}
    for rate in RATE_VALUES:
        cur.execute("INSERT INTO interest_rates(rate_percent) VALUES (?)", (rate,))
        mapping[rate] = cur.lastrowid
    conn.commit()
    return mapping


def populate_db(conn: sqlite3.Connection):
    """Populate tables with both relevant and decoy data."""
    rate_id_map = _insert_interest_rates(conn)
    cur = conn.cursor()

    # ---------------------------------------------------------
    # 1. Insert the two *relevant* swaps (3.95% and 4.08%)
    # ---------------------------------------------------------
    relevant_swaps = [
        {
            "name": "TVA Swap 2009",
            "rate": "3.95%",
            "notional": 150000,
            "term": "expiring in 2009",
            "carrying": "-369 (369)"
        },
        {
            "name": "TVA Swap 2010",
            "rate": "4.08%",
            "notional": 100000,
            "term": "expiring in 2010",
            "carrying": "-571 (571)"
        },
    ]

    for swap in relevant_swaps:
        # Insert into financial_instruments
        cur.execute(
            "INSERT INTO financial_instruments(name, category, status) VALUES (?,?,?)",
            (swap["name"], "swap", "active"),
        )
        instrument_id = cur.lastrowid

        # Insert into swaps table
        cur.execute(
            "INSERT INTO swaps(instrument_id, rate_id, term, carrying_fair) VALUES (?,?,?,?)",
            (
                instrument_id,
                rate_id_map[swap["rate"]],
                swap["term"],
                swap["carrying"],
            ),
        )
        swap_id = cur.lastrowid

        # Insert notional details — USD and current
        cur.execute(
            "INSERT INTO notional_details(swap_id, notional_amount, currency, is_current) VALUES (?,?,?,1)",
            (swap_id, swap["notional"], "USD"),
        )

    # ---------------------------------------------------------
    # 2. Insert *irrelevant* instruments to distract the agent
    # ---------------------------------------------------------
    # (a) Additional swaps that are INACTIVE or FOREIGN-CURRENCY so they
    #     should not be counted in totals.
    # (b) Other categories (options, bonds) that clutter the DB.
    #
    # We deliberately create variability in fields (multiple notional rows
    # per swap, different currencies, etc.).
    # ---------------------------------------------------------

    # Helper to randomly generate names
    def rand_name(prefix: str) -> str:
        return f"{prefix}-{random.randint(1000, 9999)}"

    # Spawn 8 decoy swap instruments
    for _ in range(8):
        rate = random.choice(RATE_VALUES)
        status = random.choice(["active", "inactive"])
        cur.execute(
            "INSERT INTO financial_instruments(name, category, status) VALUES (?,?,?)",
            (rand_name("DecoySwap"), "swap", status),
        )
        instr_id = cur.lastrowid

        cur.execute(
            "INSERT INTO swaps(instrument_id, rate_id, term, carrying_fair) VALUES (?,?,?,?)",
            (
                instr_id,
                rate_id_map[rate],
                random.choice(["expiring in 2015", "expiring in 2024", "expiring in 2030"]),
                str(random.randint(-900, 900)),
            ),
        )
        decoy_swap_id = cur.lastrowid

        # Insert between 1 and 3 notional records, none of which are both
        # USD *and* current.
        for _ in range(random.randint(1, 3)):
            cur.execute(
                "INSERT INTO notional_details(swap_id, notional_amount, currency, is_current) VALUES (?,?,?,?)",
                (
                    decoy_swap_id,
                    random.randint(10_000, 500_000),
                    random.choice(CURRENCIES),
                    random.choice([0, 0, 1]),  # bias to 0 so most are non-current
                ),
            )

    # Spawn 5 other instrument categories (bonds / options) – never counted.
    for _ in range(5):
        cat = random.choice(["bond", "option", "futures"])
        cur.execute(
            "INSERT INTO financial_instruments(name, category, status) VALUES (?,?,?)",
            (rand_name(cat.capitalize()), cat, "inactive"),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB for swap-percentage question"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite file to create or overwrite",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_db(conn)
        populate_db(conn)
        print(f"Augmented synthetic DB generated at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
