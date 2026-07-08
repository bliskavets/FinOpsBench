import argparse
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Database Generator for the derivative–losses scenario.

Compared with the minimal database, this version introduces extra tables and
many more rows that are *not* required to answer the target question.  The goal
is to lengthen the reasoning path and add distracting information so that an
agent must still navigate through indirection but can ultimately retrieve the
correct balances for the contract type "interest rate swaps" in the fiscal
years 2009 and 2008.

Schema (augmented)
------------------
1. contracts
   ├─ contract_id  INTEGER PRIMARY KEY
   └─ contract_type TEXT                 -- e.g. "interest rate swaps"

2. unrealized_losses
   ├─ loss_id      INTEGER PRIMARY KEY
   ├─ contract_id  INTEGER  REFERENCES contracts(contract_id)
   ├─ year         INTEGER
   └─ balance_kusd INTEGER              -- balance in *thousands* USD

3. valuation_sources   (added just for noise ‒ not needed for the answer)
   ├─ source_id   INTEGER PRIMARY KEY
   ├─ contract_id INTEGER  REFERENCES contracts(contract_id)
   ├─ valuation_model TEXT              -- e.g. "discounted cash-flow"
   └─ level        INTEGER              -- Fair-value hierarchy level (1 / 2 / 3)

4. loss_components     (splits every yearly balance into arbitrary components)
   ├─ component_id INTEGER PRIMARY KEY
   ├─ loss_id      INTEGER REFERENCES unrealized_losses(loss_id)
   ├─ component_name TEXT              -- e.g. "time value", "credit adjustment"
   └─ component_kusd INTEGER           -- component amount (may sum >, =, < to balance)

Only the unrealized_losses table is required to compute the final answer, but
an agent must first map a human string (contract type) to its ID in `contracts`
and then sum the 2008+2009 balances stored in `unrealized_losses`.
"""

###############################################################################
#  Helper functions                                                            #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Enable FK constraints explicitly (off by default in SQLite)
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS contracts (
            contract_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_type TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS unrealized_losses (
            loss_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id  INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            balance_kusd INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
        );

        /* Additional noise tables */
        CREATE TABLE IF NOT EXISTS valuation_sources (
            source_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id     INTEGER NOT NULL,
            valuation_model TEXT NOT NULL,
            level           INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES contracts(contract_id)
        );

        CREATE TABLE IF NOT EXISTS loss_components (
            component_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            loss_id         INTEGER NOT NULL,
            component_name  TEXT NOT NULL,
            component_kusd  INTEGER NOT NULL,
            FOREIGN KEY (loss_id) REFERENCES unrealized_losses(loss_id)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection) -> None:
    """Insert both relevant and irrelevant rows into the augmented schema."""
    cur = conn.cursor()

    # 1. CONTRACT TYPES -------------------------------------------------------
    contract_types = [
        "interest rate swaps",  # the relevant one
        "currency forwards",
        "commodity futures",
        "equity options",
    ]
    cur.executemany("INSERT OR IGNORE INTO contracts (contract_type) VALUES (?);", [(ct,) for ct in contract_types])

    # Retrieve their IDs for FK usage
    cur.execute("SELECT contract_id, contract_type FROM contracts;")
    id_map = {row[1]: row[0] for row in cur.fetchall()}

    # 2. UNREALIZED LOSSES ----------------------------------------------------
    loss_rows = []
    # Relevant rows (question years)
    loss_rows.extend([
        (id_map["interest rate swaps"], 2009, 13053),
        (id_map["interest rate swaps"], 2008, 18874),
    ])
    # Add extra – distracting – data for other years & contracts
    additional_data = [
        ("interest rate swaps", 2010, 10220),
        ("interest rate swaps", 2007,  9785),
        ("currency forwards",   2009,   812),
        ("currency forwards",   2008,  1050),
        ("commodity futures",   2009,  2300),
        ("commodity futures",   2008,  3120),
        ("equity options",      2009,   450),
        ("equity options",      2008,   560),
    ]
    for ctype, yr, bal in additional_data:
        loss_rows.append((id_map[ctype], yr, bal))

    cur.executemany(
        """
        INSERT INTO unrealized_losses (contract_id, year, balance_kusd)
        VALUES (?, ?, ?);
        """,
        loss_rows,
    )

    # 3. VALUATION SOURCES (noise) -------------------------------------------
    valuation_models = [
        ("discounted cash-flow", 2),
        ("market approach", 1),
        ("income approach", 3),
    ]
    rows_vs = []
    for ctype in contract_types:
        for model, lvl in valuation_models:
            rows_vs.append((id_map[ctype], model, lvl))
    cur.executemany(
        "INSERT INTO valuation_sources (contract_id, valuation_model, level) VALUES (?,?,?);",
        rows_vs,
    )

    # 4. LOSS COMPONENTS (noise) ---------------------------------------------
    # We split each unrealized_losses row into arbitrary components whose sum
    # may or may not reconcile exactly – purely distractive.
    cur.execute("SELECT loss_id, balance_kusd FROM unrealized_losses;")
    for loss_id, bal in cur.fetchall():
        # create two pseudo-components per loss row
        portion = int(bal * 0.6)
        remainder = bal - portion
        components = [
            (loss_id, "time value", portion),
            (loss_id, "credit adjustment", remainder),
        ]
        cur.executemany(
            "INSERT INTO loss_components (loss_id, component_name, component_kusd) VALUES (?,?,?);",
            components,
        )

    conn.commit()


###############################################################################
#  Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the derivative losses scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (will be overwritten if exists).",
    )
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh each run

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_seed_data(conn)
        print(f"Augmented synthetic database created at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
