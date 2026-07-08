import argparse
import sqlite3

"""
Augmented synthetic‐database generator for the “uncertain tax positions”
scenario.

Compared with the minimal database, this version decomposes the information
into multiple related tables, adds categories for each movement, introduces
several irrelevant tables/rows, and generally makes it harder for an agent to
retrieve the numbers in a single hop while keeping the ground-truth answer
(14.1 %) derivable.

Schema
------
1. utp_beginning_balance
       year                INTEGER  PRIMARY KEY
       opening_balance     REAL     -- balance at Jan-01 (in millions USD)

2. movement_categories     (static reference table)
       code                TEXT     PRIMARY KEY
       description         TEXT

3. utp_movements
       id                  INTEGER  PRIMARY KEY AUTOINCREMENT
       year                INTEGER  REFERENCES utp_beginning_balance(year)
       category_code       TEXT     REFERENCES movement_categories(code)
       amount              REAL     -- ± in millions USD

   –  End-of-year balance can be reconstructed via:
       opening_balance + Σ(amount) for the same year.

4. company_meta            (irrelevant noise)
       company_id          INTEGER PRIMARY KEY
       name                TEXT
       fiscal_year_end     TEXT

5. share_repurchase_stats  (irrelevant noise)
       year                INTEGER PRIMARY KEY
       shares_repurched    REAL
       total_cost          REAL

Only tables (1)–(3) are needed for the task, but (4)–(5) are added to increase
search space complexity.
"""

# ---------------------------------------------------------------------------
# Static data helpers
# ---------------------------------------------------------------------------

MOVEMENT_CATEGORIES = {
    "ADD_CURR": "Additions related to current year tax positions",
    "ADD_PRIOR": "Additions related to prior year tax positions",
    "RED_PRIOR": "Reductions related to prior year tax positions",
    "SETTL": "Settlements of tax positions",
    "BUS_COMB": "Business combinations impact",
    "LAPSE_STAT": "Lapse of statute of limitations",
    "FX": "Foreign-currency translation adjustment",
}

# Opening balances (in millions) — pulled from scenario or fabricated but
# plausible for extra years.
OPENING_BALANCES = {
    2012: 130.0,   # noise
    2013: 141.0,   # fabricated yet consistent with narrative metadata
    2014: 164.0,   # from scenario table
    2015: 191.0,   # from scenario table (balance at Jan-01 2015)
}

# Movement lines per year (amounts in millions).  Values for 2014/2015 match
# the scenario; others are noise but balanced such that a plausible ending
# figure results.
UTP_MOVEMENTS = {
    2012: [
        ("ADD_CURR", 20.0),
        ("FX", -1.0),
        ("SETTL", -10.0),
    ],
    2013: [
        ("ADD_CURR", 25.0),
        ("SETTL", -11.0),
        ("FX", -2.0),
    ],
    # 2014 matching scenario: start 164 ➜ end 191 (∆ 27)
    2014: [
        ("ADD_CURR", 31.0),
        ("ADD_PRIOR", 10.0),
        ("RED_PRIOR", -6.0),
        ("SETTL", 0.0),  # the table shows a blank/placeholder value; we
                          # model it as 0 for simplicity
        ("BUS_COMB", 5.0),
        ("LAPSE_STAT", -11.0),
        ("FX", -2.0),
    ],
    # 2015 matching scenario: start 191 ➜ end 218 (∆ 27)
    2015: [
        ("ADD_CURR", 31.0),
        ("ADD_PRIOR", 53.0),
        ("RED_PRIOR", -18.0),
        ("SETTL", -32.0),
        ("BUS_COMB", 0.0),
        ("LAPSE_STAT", -5.0),
        ("FX", -2.0),
    ],
}

# Irrelevant share-repurchase data (noise)
SHARE_REPURCHASE = {
    2014: (25.8, 2300.0),  # million shares, total cost (in millions USD)
    2015: (16.0, 1600.0),
}

# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing objects to make the script idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS share_repurchase_stats;
        DROP TABLE IF EXISTS company_meta;
        DROP TABLE IF EXISTS utp_movements;
        DROP TABLE IF EXISTS movement_categories;
        DROP TABLE IF EXISTS utp_beginning_balance;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE utp_beginning_balance (
            year             INTEGER PRIMARY KEY,
            opening_balance  REAL NOT NULL
        );

        CREATE TABLE movement_categories (
            code         TEXT PRIMARY KEY,
            description  TEXT NOT NULL
        );

        CREATE TABLE utp_movements (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL REFERENCES utp_beginning_balance(year),
            category_code  TEXT    NOT NULL REFERENCES movement_categories(code),
            amount         REAL    NOT NULL
        );

        -- Irrelevant tables ----------------------------------------------------
        CREATE TABLE company_meta (
            company_id      INTEGER PRIMARY KEY,
            name            TEXT,
            fiscal_year_end TEXT
        );

        CREATE TABLE share_repurchase_stats (
            year            INTEGER PRIMARY KEY,
            shares_repurched REAL,
            total_cost      REAL
        );
        """
    )

    # Populate movement category reference data
    cur.executemany(
        "INSERT INTO movement_categories (code, description) VALUES (?, ?);",
        MOVEMENT_CATEGORIES.items(),
    )

    # Populate opening balances
    cur.executemany(
        "INSERT INTO utp_beginning_balance (year, opening_balance) VALUES (?, ?);",
        OPENING_BALANCES.items(),
    )

    # Populate movements
    for yr, moves in UTP_MOVEMENTS.items():
        cur.executemany(
            "INSERT INTO utp_movements (year, category_code, amount) VALUES (?, ?, ?);",
            [(yr, cat, amt) for cat, amt in moves],
        )

    # Populate irrelevant tables
    cur.execute(
        "INSERT INTO company_meta (company_id, name, fiscal_year_end) VALUES (1, 'ExampleCorp plc', '31-December');"
    )

    cur.executemany(
        "INSERT INTO share_repurchase_stats (year, shares_repurched, total_cost) VALUES (?, ?, ?);",
        [(yr, data[0], data[1]) for yr, data in SHARE_REPURCHASE.items()],
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for uncertain tax positions scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
