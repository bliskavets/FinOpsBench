import argparse
import sqlite3
from pathlib import Path

# Synthetic database generator for the Loews Hotels scenario
# Only the tables/columns necessary for answering the target question are created.
# The agent will later access this data exclusively through the provided tool layer.

HOTELS_DATA = [
    # name, city/state (optional), contract_type, expiry_year, renewal_years
    ("Loews Annapolis Hotel", "Annapolis, MD", "owned", None, None),
    ("Loews Coronado Bay", "San Diego, CA", "land lease", 2034, 0),
    ("Loews Denver Hotel", "Denver, CO", "owned", None, None),
    ("The Don Cesar", "St. Pete Beach, FL", "management contract", None, None),
    ("Hard Rock Hotel (Universal Orlando)", "Orlando, FL", "management contract", None, None),
    ("Loews Lake Las Vegas", "Henderson, NV", "management contract", None, None),
    ("Loews Le Concorde Hotel", "Quebec City, Canada", "land lease", 2069, 0),
    ("The Madison – A Loews Hotel", "Washington, DC", "management contract", 2021, 0),
    ("Loews Miami Beach Hotel", "Miami Beach, FL", "owned", None, None),
    ("Loews New Orleans Hotel", "New Orleans, LA", "management contract", 2018, 0),
    ("Loews Philadelphia Hotel", "Philadelphia, PA", "owned", None, None),
    ("Loews Portofino Bay Hotel (Universal Orlando)", "Orlando, FL", "management contract", None, None),
    ("Loews Regency Hotel", "New York, NY", "land lease", 2013, 47),
    ("Loews Royal Pacific Resort (Universal Orlando)", "Orlando, FL", "management contract", None, None),
    # Target hotel for the question – includes both expiry and renewal data
    ("Loews Santa Monica Beach Hotel", "Santa Monica, CA", "management contract", 2018, 5),
    ("Loews Vanderbilt Hotel", "Nashville, TN", "owned", None, None),
    ("Loews Ventana Canyon", "Tucson, AZ", "management contract", 2019, 0),
    ("Loews Hotel Vogue", "Montreal, Canada", "owned", None, None)
]

def create_hotels_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS hotels (
            name TEXT PRIMARY KEY,
            location TEXT,
            contract_type TEXT,
            expiry_year INTEGER,   -- nullable. If NULL, no explicit expiry in the data.
            renewal_years INTEGER  -- nullable. If NULL, treated as 0.
        );
        """
    )
    conn.commit()

def populate_hotels_table(conn):
    conn.executemany(
        """
        INSERT OR REPLACE INTO hotels (name, location, contract_type, expiry_year, renewal_years)
        VALUES (?, ?, ?, ?, ?);
        """,
        HOTELS_DATA,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Loews Hotels scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    db_path = Path(args.output)

    # Remove existing DB if present to ensure idempotency.
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))

    try:
        create_hotels_table(conn)
        populate_hotels_table(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()