import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This *augmented* generator produces a noticeably more complex schema than the
# minimal version used in the basic environment.  Several tables are created so
# that an agent has to traverse foreign-key relationships (option_types ➜
# contracts ➜ price_terms, etc.) to ultimately discover the single numerical
# values that matter for the target question.
#
# Besides the data that is strictly required to solve the question, the script
# also inserts a handful of *distractor* rows (extra option contracts for other
# years, spurious derivative instruments, noisy historical price series …).
# These are intended to increase the search space and raise the difficulty for
# an uninformed agent – yet they do **not** alter the ground-truth answer.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the augmented database schema."""

    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS option_types (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL            -- e.g. "put", "call", "swap"
        );

        CREATE TABLE IF NOT EXISTS expirations (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS contracts (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            option_type_id   INTEGER NOT NULL REFERENCES option_types(id),
            expiration_id    INTEGER NOT NULL REFERENCES expirations(id),
            volume_per_day   INTEGER NOT NULL,
            description      TEXT
        );

        -- Generic key-value table for *monetary* terms associated with a
        -- contract.  The same contract can have many different monetary terms
        -- stored here (premium, strike, average_price, etc.).
        CREATE TABLE IF NOT EXISTS price_terms (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id   INTEGER NOT NULL REFERENCES contracts(id),
            term_type     TEXT NOT NULL,              -- e.g. "average_exercise"
            price         REAL NOT NULL,
            currency      TEXT NOT NULL DEFAULT 'USD'
        );

        -- Optional: pseudo historical daily marks that serve as distractors.
        CREATE TABLE IF NOT EXISTS price_history (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id   INTEGER NOT NULL REFERENCES contracts(id),
            quote_date    TEXT NOT NULL,              -- ISO date
            mark_price    REAL NOT NULL,
            currency      TEXT NOT NULL DEFAULT 'USD'
        );
        """
    )
    conn.commit()


def insert_reference_data(conn: sqlite3.Connection) -> None:
    """Insert basic reference rows for option types and expiration years."""

    option_types = ["put", "call", "swap"]
    years = [2008, 2009, 2010]

    conn.executemany("INSERT OR IGNORE INTO option_types(name) VALUES (?);", [(t,) for t in option_types])
    conn.executemany("INSERT OR IGNORE INTO expirations(year) VALUES (?);", [(y,) for y in years])
    conn.commit()


def _id_for(conn: sqlite3.Connection, table: str, column: str, value):
    cur = conn.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    res = cur.fetchone()
    if res is None:
        raise RuntimeError(f"Unable to find id in {table} where {column}={value}")
    return res[0]


def populate_core_contracts(conn: sqlite3.Connection) -> None:
    """Insert the *crucial* 2009 put/call contracts plus several distractors."""

    # Obtain foreign keys first
    put_type_id = _id_for(conn, "option_types", "name", "put")
    call_type_id = _id_for(conn, "option_types", "name", "call")
    swap_type_id = _id_for(conn, "option_types", "name", "swap")

    exp_2009_id = _id_for(conn, "expirations", "year", 2009)
    exp_2008_id = _id_for(conn, "expirations", "year", 2008)
    exp_2010_id = _id_for(conn, "expirations", "year", 2010)

    # Important contracts for the question
    contracts = [
        {
            "option_type_id": put_type_id,
            "expiration_id": exp_2009_id,
            "volume_per_day": 20000,
            "description": "Western OSM purchased puts (core record)"
        },
        {
            "option_type_id": call_type_id,
            "expiration_id": exp_2009_id,
            "volume_per_day": 15000,
            "description": "Western OSM written calls (core record)"
        },
    ]

    # Additional distracting contracts
    contracts.extend([
        {
            "option_type_id": put_type_id,
            "expiration_id": exp_2008_id,
            "volume_per_day": 10000,
            "description": "Legacy 2008 hedging puts"
        },
        {
            "option_type_id": call_type_id,
            "expiration_id": exp_2010_id,
            "volume_per_day": 8000,
            "description": "Forward 2010 call overwrites"
        },
        {
            "option_type_id": swap_type_id,
            "expiration_id": exp_2009_id,
            "volume_per_day": 5000,
            "description": "Fixed-for-floating crude swaps"
        },
    ])

    # Insert contracts
    contract_rows = [
        (
            c["option_type_id"],
            c["expiration_id"],
            c["volume_per_day"],
            c["description"],
        )
        for c in contracts
    ]
    cur = conn.executemany(
        """
        INSERT INTO contracts(option_type_id, expiration_id, volume_per_day, description)
        VALUES (?,?,?,?);
        """,
        contract_rows,
    )
    conn.commit()

    # Map returned rowids back to the dicts so we can reference them when
    # populating `price_terms` and `price_history`.
    inserted_ids = [row[0] for row in conn.execute("SELECT id FROM contracts ORDER BY id").fetchall()]
    for d, cid in zip(contracts, inserted_ids):
        d["id"] = cid

    # ------------------------------------------------------------------
    # PRICE TERMS
    # ------------------------------------------------------------------
    price_terms = [
        # Core records (question-relevant)
        (contracts[0]["id"], "average_exercise", 50.50, "USD"),  # 2009 put average price
        (contracts[1]["id"], "average_exercise", 90.50, "USD"),  # 2009 call average price

        # Distractors: same term type but different years / option kinds
        (contracts[2]["id"], "average_exercise", 75.00, "USD"),  # 2008 put
        (contracts[3]["id"], "average_exercise", 82.25, "USD"),  # 2010 call

        # Different term type entirely
        (contracts[4]["id"], "fixed_swap_price", 68.40, "USD"),
    ]

    conn.executemany(
        """
        INSERT INTO price_terms (contract_id, term_type, price, currency) VALUES (?,?,?,?);
        """,
        price_terms,
    )
    conn.commit()

    # ------------------------------------------------------------------
    # PRICE HISTORY  –  purely decorative
    # ------------------------------------------------------------------
    for c in contracts:
        cid = c["id"]
        start = date(2008, 1, 1)
        for i in range(0, 5):  # insert 5 fake daily marks per contract
            quote_day = start + timedelta(days=i)
            mark = round(random.uniform(40.0, 100.0), 2)
            conn.execute(
                """
                INSERT INTO price_history(contract_id, quote_date, mark_price)
                VALUES (?,?,?);
                """,
                (cid, quote_day.isoformat(), mark),
            )
    conn.commit()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_reference_data(conn)
        populate_core_contracts(conn)

    print(f"Augmented synthetic database generated at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
