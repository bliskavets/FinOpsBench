import argparse
import sqlite3
from pathlib import Path

"""
This augmented DB generator introduces a more granular schema that splits the
fuel-hedge information across multiple related tables and adds several
irrelevant tables/records to increase task complexity.

Tables created
--------------
1. counterparties
   - counterparty_id TEXT PRIMARY KEY
   - name TEXT

2. fuel_hedge_contracts
   - contract_id TEXT PRIMARY KEY
   - year INTEGER NOT NULL
   - counterparty_id TEXT NOT NULL REFERENCES counterparties(counterparty_id)
   - weighted_avg_contract_price REAL NOT NULL

3. fuel_hedge_volumes
   - contract_id TEXT NOT NULL REFERENCES fuel_hedge_contracts(contract_id)
   - gallons_hedged INTEGER NOT NULL

4. recycling_hedge_contracts   (distractor – not required for the answer)
   - contract_id TEXT PRIMARY KEY
   - commodity TEXT
   - year INTEGER
   - floor_price REAL
   - cap_price REAL
"""

# ---------------------------------------------------------------------------
# Synthetic data reflecting the true facts required for the answer.
# ---------------------------------------------------------------------------
COUNTERPARTIES = [
    ("C1", "First National Bank"),
    ("C2", "Global Commodities LLC"),
    ("C3", "Northern Energy Partners"),
]

# contract_id, year, counterparty_id, weighted_avg_contract_price
FUEL_HEDGE_CONTRACTS = [
    # --- 2014 contracts (total gallons = 27,000,000) -----------------------
    ("FH14A", 2014, "C1", 3.79),
    ("FH14B", 2014, "C2", 3.83),

    # --- 2015 contracts (total gallons = 18,000,000) -----------------------
    ("FH15A", 2015, "C1", 3.72),
    ("FH15B", 2015, "C3", 3.76),

    # --- 2016 contracts (total gallons = 12,000,000) -----------------------
    ("FH16A", 2016, "C2", 3.67),
    ("FH16B", 2016, "C3", 3.69),

    # --- Irrelevant 2017 contract (decoy) ----------------------------------
    ("FH17A", 2017, "C1", 3.55),
]

# contract_id, gallons_hedged
FUEL_HEDGE_VOLUMES = [
    ("FH14A", 10_000_000),
    ("FH14B", 17_000_000),
    ("FH15A", 9_000_000),
    ("FH15B", 9_000_000),
    ("FH16A", 7_000_000),
    ("FH16B", 5_000_000),
    ("FH17A", 9_000_000),
]

# A few recycling hedge contracts (noise)
RECYCLING_HEDGE_CONTRACTS = [
    ("RC14A", "OCC", 2014, 80.0, 110.0),
    ("RC15A", "ONP", 2015, 60.0, 90.0),
    ("RC16A", "OCC", 2016, 75.0, 105.0),
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS counterparties (
            counterparty_id TEXT PRIMARY KEY,
            name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_hedge_contracts (
            contract_id TEXT PRIMARY KEY,
            year INTEGER NOT NULL,
            counterparty_id TEXT NOT NULL,
            weighted_avg_contract_price REAL NOT NULL,
            FOREIGN KEY(counterparty_id) REFERENCES counterparties(counterparty_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_hedge_volumes (
            contract_id TEXT NOT NULL,
            gallons_hedged INTEGER NOT NULL,
            FOREIGN KEY(contract_id) REFERENCES fuel_hedge_contracts(contract_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS recycling_hedge_contracts (
            contract_id TEXT PRIMARY KEY,
            commodity TEXT,
            year INTEGER,
            floor_price REAL,
            cap_price REAL
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executemany(
        "INSERT OR REPLACE INTO counterparties (counterparty_id, name) VALUES (?, ?);",
        COUNTERPARTIES,
    )

    cur.executemany(
        """
        INSERT OR REPLACE INTO fuel_hedge_contracts (
            contract_id, year, counterparty_id, weighted_avg_contract_price
        ) VALUES (?, ?, ?, ?);
        """,
        FUEL_HEDGE_CONTRACTS,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO fuel_hedge_volumes (contract_id, gallons_hedged) VALUES (?, ?);",
        FUEL_HEDGE_VOLUMES,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO recycling_hedge_contracts (contract_id, commodity, year, floor_price, cap_price) VALUES (?, ?, ?, ?, ?);",
        RECYCLING_HEDGE_CONTRACTS,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the fuel-hedge question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start clean each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()