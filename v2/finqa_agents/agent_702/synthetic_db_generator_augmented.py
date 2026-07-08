import argparse
import os
import sqlite3

"""
Synthetic Database Generator (augmented version)
==============================================
This script creates a *richer* SQLite database than the minimal one used in
step-2.  The goal is to make the reasoning path longer (multiple hops and a
join) while still containing all the information required to derive the 2015
unfavourable foreign-currency impact that hit operating expenses.

Schema overview
---------------
1. category_codes
   • code TEXT PRIMARY KEY
   • description TEXT            – human-readable name of the financial item

   Example rows: ('REV', 'Revenue'), ('NET', 'Net earnings'),
   ('OPE', 'Operating expenses'), ('COGS', 'Cost of goods sold'), …

2. fx_impact_entries
   • id                INTEGER PRIMARY KEY AUTOINCREMENT
   • year              INTEGER          – calendar year
   • category_code     TEXT             – FK → category_codes.code
   • direction         TEXT             – 'favourable' | 'unfavourable'
   • impact_million_usd INTEGER         – magnitude (always positive number)
   • notes             TEXT             – free-form comments (noise column)

   An *unfavourable* impact on revenues for 2015 of USD 243 m would therefore
   be stored as:
       year = 2015, category_code = 'REV', direction = 'unfavourable',
       impact_million_usd = 243

3. currency_rates  (COMPLETELY IRRELEVANT for this particular task)
   • as_of_date  TEXT
   • currency    TEXT
   • usd_rate    REAL
   The table is added as a decoy so that models might waste cycles querying
   it.  It is *never* needed to reach the final answer because all FX impacts
   are already expressed in USD.

Data population
---------------
— The true signal rows required to answer the question:
    (year = 2015, category REV, direction unfavourable, impact 243)
    (year = 2015, category NET, direction unfavourable, impact 31)

— Some additional rows that are *not* useful but look plausible:
    2016 figures (REV/NET), 2014 figures, a favourable impact example, etc.

The agent, if it wants the 2015 operating-expense hit, must:
 1. look up the revenue impact row for 2015
 2. look up the net-earnings impact row for 2015
 3. subtract the two (done in a tool, not in SQL directly)

The database path (via a JOIN on category_codes) is now two levels deep
compared with the original minimal schema.
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_tables(con: sqlite3.Connection):
    cur = con.cursor()

    # 1) category_codes master table
    cur.execute(
        """CREATE TABLE IF NOT EXISTS category_codes (
                code TEXT PRIMARY KEY,
                description TEXT NOT NULL
            );"""
    )

    # 2) main fact table with FX impacts
    cur.execute(
        """CREATE TABLE IF NOT EXISTS fx_impact_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                category_code TEXT NOT NULL,
                direction TEXT CHECK(direction IN ('favourable','unfavourable')) NOT NULL,
                impact_million_usd INTEGER NOT NULL,
                notes TEXT,
                FOREIGN KEY (category_code) REFERENCES category_codes(code)
            );"""
    )

    # 3) completely irrelevant currency FX rates table (decoy)
    cur.execute(
        """CREATE TABLE IF NOT EXISTS currency_rates (
                as_of_date TEXT NOT NULL,
                currency TEXT NOT NULL,
                usd_rate REAL NOT NULL,
                PRIMARY KEY (as_of_date, currency)
            );"""
    )

    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert categories (some useful, some noise)
    categories = [
        ("REV", "Revenue"),
        ("NET", "Net earnings"),
        ("OPE", "Operating expenses"),
        ("COGS", "Cost of goods sold"),
        ("SGA", "Selling, general & administrative"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO category_codes (code, description) VALUES (?, ?);",
        categories,
    )

    # True signal rows (+ a few distractors)
    fx_rows = [
        # year, category_code, direction, impact_million_usd, notes
        (2015, "REV", "unfavourable", 243, "Stronger USD vs basket"),
        (2015, "NET", "unfavourable", 31, "Flow-through to bottom line"),
        (2016, "REV", "unfavourable", 100, "Prior year comparison"),
        (2016, "NET", "unfavourable", 10, "Prior year comparison"),
        # Irrelevant / decoy rows
        (2015, "COGS", "favourable", 15, "Sourcing advantage"),
        (2014, "REV", "unfavourable", 107, "Legacy data"),
        (2014, "NET", "unfavourable", 12, "Legacy data"),
        (2017, "REV", "unfavourable", 180, "Projection / not discussed"),
        (2017, "NET", "unfavourable", 25, "Projection / not discussed"),
    ]
    cur.executemany(
        """
        INSERT INTO fx_impact_entries
            (year, category_code, direction, impact_million_usd, notes)
        VALUES (?, ?, ?, ?, ?);
        """,
        fx_rows,
    )

    # Insert some random FX rates (decoy)
    rates = [
        ("2015-12-31", "EUR", 1.09),
        ("2015-12-31", "GBP", 1.47),
        ("2015-12-31", "BRL", 0.26),
        ("2016-12-31", "EUR", 1.05),
        ("2016-12-31", "INR", 0.015),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currency_rates (as_of_date, currency, usd_rate) VALUES (?, ?, ?);",
        rates,
    )

    con.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure a clean slate
    if os.path.exists(args.output):
        os.remove(args.output)

    con = sqlite3.connect(args.output)
    try:
        create_tables(con)
        populate_data(con)
    finally:
        con.close()

    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
