import argparse
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This script builds a *richer* SQLite schema than the one used in the basic
version.  The goal is to preserve a (multi-hop) path to the two key numeric
facts required for the answer while adding additional structure and plenty of
irrelevant/distracting data.

Schema (entity-relationship view)
=================================
companies          1 ──< debt_items >── 1  fiscal_years
                       |            
                       └────< debt_amounts (per table column) 

Tables & columns
----------------
1. companies(
       company_id   INTEGER PRIMARY KEY,
       name         TEXT    NOT NULL UNIQUE
   )
2. fiscal_years(
       fiscal_year_id INTEGER PRIMARY KEY,
       yr             INTEGER NOT NULL UNIQUE
   )
3. debt_items(
       debt_item_id   INTEGER PRIMARY KEY,
       company_id     INTEGER NOT NULL REFERENCES companies(company_id),
       fiscal_year_id INTEGER NOT NULL REFERENCES fiscal_years(fiscal_year_id),
       description    TEXT    NOT NULL
   )
4. debt_amounts(
       amount_id      INTEGER PRIMARY KEY,
       debt_item_id   INTEGER NOT NULL REFERENCES debt_items(debt_item_id),
       column_index   INTEGER NOT NULL,        -- 1 = first col, 2 = second col
       amount         REAL    NOT NULL         -- USD millions as signed real
   )

Key rows that will ultimately be used by the agent / tools:
   Company : "Kinder Morgan" (id=1)
   Year    : 2013            (id=1)
   • "current maturities of long-term debt"  (amount -1263.3 in column 1)
   • "total long-term debt 2013 kmp"         (amount 10282.8 in column 1)

Everything else inserted below is noise meant to mislead a naïve agent.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _exec(cur, sql, params=()):
    cur.execute(sql, params)

###############################################################################
# Database builder                                                            #
###############################################################################

def build_augmented_db(path: str):
    # Ensure parent directory exists, then (over)write DB
    Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(path)
    cur = con.cursor()

    # Drop previous run (idempotency)
    for tbl in ("debt_amounts", "debt_items", "fiscal_years", "companies"):
        _exec(cur, f"DROP TABLE IF EXISTS {tbl}")

    # Create tables
    _exec(cur, """
        CREATE TABLE companies(
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        )""")

    _exec(cur, """
        CREATE TABLE fiscal_years(
            fiscal_year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            yr             INTEGER NOT NULL UNIQUE
        )""")

    _exec(cur, """
        CREATE TABLE debt_items(
            debt_item_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            description    TEXT NOT NULL,
            FOREIGN KEY(company_id)      REFERENCES companies(company_id),
            FOREIGN KEY(fiscal_year_id)  REFERENCES fiscal_years(fiscal_year_id)
        )""")

    _exec(cur, """
        CREATE TABLE debt_amounts(
            amount_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            debt_item_id INTEGER NOT NULL,
            column_index INTEGER NOT NULL,   -- 1 == first column
            amount       REAL    NOT NULL,
            FOREIGN KEY(debt_item_id) REFERENCES debt_items(debt_item_id)
        )""")

    # ------------------------------------------------------------------
    # Populate reference tables (companies & fiscal years)
    # ------------------------------------------------------------------
    companies = ["Kinder Morgan", "Foo Energy", "Bar Resources"]
    fiscal_years = [2012, 2013, 2014]

    cur.executemany("INSERT INTO companies(name) VALUES (?)", [(c,) for c in companies])
    cur.executemany("INSERT INTO fiscal_years(yr) VALUES (?)", [(y,) for y in fiscal_years])

    # Map to ids for convenience
    cur.execute("SELECT company_id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT fiscal_year_id, yr FROM fiscal_years")
    fy_id_map = {yr: fid for fid, yr in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert debt items (a mix of relevant + irrelevant rows)
    # ------------------------------------------------------------------
    helper_rows = []  # list of (company, year, description, col1_amt, col2_amt)

    # Relevant rows for Kinder Morgan, FY 2013 (column-1 values matter)
    helper_rows += [
        ("Kinder Morgan", 2013, "current maturities of long-term debt", -1263.3, -596.6),
        ("Kinder Morgan", 2013, "total long-term debt 2013 kmp", 10282.8, 10007.5),
    ]

    # Distractor rows for same company but different year
    helper_rows += [
        ("Kinder Morgan", 2012, "current maturities of long-term debt", -950.0, -480.0),
        ("Kinder Morgan", 2012, "total long-term debt 2012 kmp", 9800.0, 9300.0),
    ]

    # Distractor rows for other companies
    helper_rows += [
        ("Foo Energy", 2013, "current maturities of long-term debt", -500.0, -250.0),
        ("Foo Energy", 2013, "total long-term debt 2013", 6000.0, 5800.0),
        ("Bar Resources", 2014, "current maturities of long-term debt", -300.0, -150.0),
        ("Bar Resources", 2014, "total long-term debt 2014", 4500.0, 4300.0),
    ]

    # Additional irrelevant debt descriptions (noise)
    helper_rows += [
        ("Kinder Morgan", 2013, "unamortized debt discount on long-term debt", -20.3, -21.2),
        ("Kinder Morgan", 2013, "other miscellaneous subsidiary debt", 1.3, 1.3),
        ("Foo Energy", 2013, "bridge loan facility", 200.0, 190.0),
    ]

    # Insert rows into debt_items and debt_amounts
    for comp, yr, desc, col1_amt, col2_amt in helper_rows:
        company_id = company_id_map[comp]
        fiscal_id  = fy_id_map[yr]
        _exec(cur, "INSERT INTO debt_items(company_id, fiscal_year_id, description) VALUES (?,?,?)", (company_id, fiscal_id, desc))
        debt_item_id = cur.lastrowid
        # two columns worth of data
        cur.executemany(
            "INSERT INTO debt_amounts(debt_item_id, column_index, amount) VALUES (?,?,?)",
            [
                (debt_item_id, 1, col1_amt),
                (debt_item_id, 2, col2_amt),
            ],
        )

    con.commit()
    con.close()

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create")
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")

if __name__ == "__main__":
    main()
