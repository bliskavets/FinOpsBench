import argparse
import sqlite3
from pathlib import Path

"""
This *augmented* database generator produces a richer schema than the minimal
version.  It intentionally breaks the information needed to compute the total
value of an executive’s 2008 stock-option grant across several related tables
so that an agent must take multiple hops (and potentially traverse decoy data)
to retrieve the correct pieces.

Schema
------
1. executives
       id         INTEGER  PRIMARY KEY
       name       TEXT      -- full legal name used in the narrative
       division   TEXT      -- business division / dummy meta-data

2. option_prices
       id         INTEGER  PRIMARY KEY
       year       INTEGER
       price      REAL      -- exercise price per option for that year

3. option_grants
       id             INTEGER  PRIMARY KEY
       executive_id   INTEGER   REFERENCES executives(id)
       grant_year     INTEGER
       option_count   INTEGER
       price_id       INTEGER   REFERENCES option_prices(id)
       vesting_term   TEXT      -- extra, not required for answer

The correct path is: executives -> option_grants -> option_prices.
Several extra rows are inserted that are *irrelevant* to the answer but are
meant to confuse naïve strategies (e.g. grants from other years with different
prices, executives with multiple divisions, etc.).
"""

# ---------------------------------------------------------------------------
# Synthetic data to populate the tables
# ---------------------------------------------------------------------------

officer_records = [
    # (name, division)
    ("j . wayne leonard",         "Nuclear Operations"),
    ("leo p . denault",           "Finance"),            # <— target
    ("richard j . smith",         "Generation"),
    ("e . renae conley",          "Customer Service"),
    ("hugh t . mcdonald",         "Arkansas"),
    ("haley fisackerly",          "Mississippi"),
    ("joseph f . domino",         "Entergy Services"),
    ("roderick k . west",         "Utility Operations"),
    ("theodore h . bunting jr .", "Transmission"),
    ("carolyn shanks",            "System Planning"),
    # Extra decoy executives
    ("anthony lewis",             "Human Resources"),
    ("stephanie g . hall",        "Regulatory"),
]

# Option-exercise prices by year – intentionally include some years that are
# not referenced by the question and a duplicate entry for 2008 with a bogus
# price to make the environment noisier.
price_records = [
    (2006, 92.50),
    (2007, 101.35),
    (2008, 108.20),   # correct price
    (2008, 95.10),    # distracting duplicate (never referenced by target row)
    (2009, 110.75),
    (2010, 113.40),
]

# Grants:  tuples -> (executive_name, grant_year, option_count, correct_price)
# We use correct_price to look up the *id* of the price row we want to link.
# For some decoy rows we deliberately refer to the *wrong* 2008 price to add
# noisy data relationships.
grant_templates = [
    ("j . wayne leonard",         2008, 175000, 108.20),
    ("leo p . denault",           2008,  50000, 108.20),  # <— target row
    ("richard j . smith",         2008,  35000, 108.20),
    ("e . renae conley",          2008,  15600, 108.20),
    ("hugh t . mcdonald",         2008,   7000, 108.20),
    ("haley fisackerly",          2008,   5000, 108.20),
    ("joseph f . domino",         2008,   7000, 108.20),
    ("roderick k . west",         2008,   8000, 108.20),
    ("theodore h . bunting jr .", 2008,  18000, 108.20),
    ("carolyn shanks",            2008,   7000, 108.20),
    # Additional noisy grants (other years or wrong price id for 2008)
    ("leo p . denault",           2007,  42000, 101.35),
    ("leo p . denault",           2009,  55000, 110.75),
    ("anthony lewis",             2008,  40000, 95.10),   # wrong price version
    ("stephanie g . hall",        2010,  25000, 113.40),
]

# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure idempotency when re-running the script during development
    cur.executescript(
        """
        DROP TABLE IF EXISTS option_grants;
        DROP TABLE IF EXISTS option_prices;
        DROP TABLE IF EXISTS executives;
        """
    )

    # 1. executives table
    cur.execute(
        """
        CREATE TABLE executives (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL UNIQUE,
            division  TEXT
        )
        """
    )

    # 2. option_prices table
    cur.execute(
        """
        CREATE TABLE option_prices (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL,
            price REAL NOT NULL
        )
        """
    )

    # 3. option_grants table
    cur.execute(
        """
        CREATE TABLE option_grants (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            executive_id  INTEGER NOT NULL,
            grant_year    INTEGER NOT NULL,
            option_count  INTEGER NOT NULL,
            price_id      INTEGER NOT NULL,
            vesting_term  TEXT,
            FOREIGN KEY(executive_id) REFERENCES executives(id),
            FOREIGN KEY(price_id)     REFERENCES option_prices(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert executives
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO executives (name, division) VALUES (?, ?)",
        officer_records,
    )

    # Build mapping from name -> id for easier grant insertion later
    cur.execute("SELECT id, name FROM executives")
    exec_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert option prices
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO option_prices (year, price) VALUES (?, ?)",
        price_records,
    )
    # Build mapping (year, price) -> id (handle duplicate 2008 prices)
    cur.execute("SELECT id, year, price FROM option_prices")
    price_id_map = {(row[1], row[2]): row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert option grants
    # ------------------------------------------------------------------
    grant_rows = []
    for name, yr, count, price in grant_templates:
        exec_id = exec_id_map[name]
        price_id = price_id_map[(yr, price)]
        grant_rows.append((exec_id, yr, count, price_id, "4 years"))

    cur.executemany(
        "INSERT INTO option_grants (executive_id, grant_year, option_count, price_id, vesting_term) "
        "VALUES (?, ?, ?, ?, ?)",
        grant_rows,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with complex schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # overwrite to keep things deterministic

    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
