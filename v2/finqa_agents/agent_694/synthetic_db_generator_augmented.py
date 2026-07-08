import argparse
import sqlite3
from pathlib import Path
from typing import Dict

"""
synthetic_db_generator_augmented.py
────────────────────────────────────
Creates a *richer* SQLite database than the initial version.  The schema is
normalised and contains multiple hedge contracts per hedge type.  The numbers
for foreign-currency hedges still aggregate to 1.3 billion (2012) and
1.7 billion (2011) so that the correct answer (-23.5 %) remains derivable – but
an agent must ❶ identify the relevant hedge type, ❷ enumerate all its
contracts, ❸ fetch each contract’s notional amount for the relevant years,
❹ convert mixed units to a common scale, and finally ❺ aggregate before doing
the percentage math.

Additional hedge types, contracts and years are inserted to act as distractors.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ────────────────────────────────────────────────────────────────────────────
# Helpers                                                                    
# ────────────────────────────────────────────────────────────────────────────

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Lookup table of hedge categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Each individual hedge contract belongs to exactly one hedge type
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_contracts (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id  INTEGER NOT NULL,
            name     TEXT NOT NULL,
            FOREIGN KEY (type_id) REFERENCES hedge_types(id)
        );
        """
    )

    # Time-series of notionals for each contract (annual snapshot)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hedge_positions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id    INTEGER NOT NULL,
            as_of_year     INTEGER NOT NULL,
            notional_value REAL    NOT NULL,
            unit           TEXT   NOT NULL,            -- "billion" | "million"
            FOREIGN KEY (contract_id) REFERENCES hedge_contracts(id)
        );
        """
    )

    conn.commit()


def _insert_hedge_types(cur) -> Dict[str, int]:
    """Insert hedge categories and return mapping name ➞ id."""
    names = [
        "foreign_currency",
        "interest_rate",
        "commodity",
        "equity",
    ]
    cur.executemany("INSERT OR IGNORE INTO hedge_types(name) VALUES (?)", [(n,) for n in names])
    cur.connection.commit()
    cur.execute("SELECT id, name FROM hedge_types")
    return {name: hid for hid, name in cur.fetchall()}


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    type_ids = _insert_hedge_types(cur)

    # 1️⃣  Define hedge contracts ----------------------------------------------------
    contracts = [
        # Foreign-currency hedges (relevant)
        (type_ids["foreign_currency"], "FX-Hedge-A"),
        (type_ids["foreign_currency"], "FX-Hedge-B"),
        (type_ids["foreign_currency"], "FX-Hedge-C"),  # 2011-only contract

        # Distraction hedge contracts ------------------------------------------------
        (type_ids["interest_rate"],   "IR-Swap-Alpha"),
        (type_ids["interest_rate"],   "IR-Swap-Beta"),
        (type_ids["commodity"],       "Oil-Hedge-Z"),
        (type_ids["equity"],          "Equity-Collar-X"),
    ]

    cur.executemany(
        "INSERT INTO hedge_contracts(type_id, name) VALUES (?, ?)", contracts
    )
    cur.connection.commit()

    # Map contract name ➞ id for later convenience
    cur.execute("SELECT id, name FROM hedge_contracts")
    contract_ids: Dict[str, int] = {n: cid for cid, n in cur.fetchall()}

    # 2️⃣  Insert position snapshots --------------------------------------------------
    positions = [
        # ---------------- FOREIGN-CURRENCY (critical path) ----------------------
        # 2012 aggregate must equal 1.3 billion
        (contract_ids["FX-Hedge-A"], 2012, 800,  "million"),   # 0.8 Bn
        (contract_ids["FX-Hedge-B"], 2012, 0.5,  "billion"),   # 0.5 Bn
        # 2011 aggregate must equal 1.7 billion
        (contract_ids["FX-Hedge-A"], 2011, 700,  "million"),   # 0.7 Bn
        (contract_ids["FX-Hedge-B"], 2011, 0.6,  "billion"),   # 0.6 Bn
        (contract_ids["FX-Hedge-C"], 2011, 400,  "million"),   # 0.4 Bn
        # Additional years (noise)
        (contract_ids["FX-Hedge-A"], 2010, 650,  "million"),
        (contract_ids["FX-Hedge-B"], 2013, 0.55, "billion"),

        # ---------------- INTEREST-RATE (distractors) --------------------------
        (contract_ids["IR-Swap-Alpha"], 2012, 503, "million"),
        (contract_ids["IR-Swap-Beta"],  2012, 120, "million"),
        (contract_ids["IR-Swap-Alpha"], 2011, 450, "million"),

        # ---------------- COMMODITY & EQUITY (more noise) ----------------------
        (contract_ids["Oil-Hedge-Z"],      2012, 250, "million"),
        (contract_ids["Equity-Collar-X"],  2012, 1.1, "billion"),
    ]

    cur.executemany(
        """
        INSERT INTO hedge_positions(contract_id, as_of_year, notional_value, unit)
        VALUES (?, ?, ?, ?)
        """,
        positions,
    )
    cur.connection.commit()


# ────────────────────────────────────────────────────────────────────────────
# Entry-point                                                                 
# ────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Target path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh each run

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
