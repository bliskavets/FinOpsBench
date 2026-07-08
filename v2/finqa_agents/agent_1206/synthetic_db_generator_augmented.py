import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
#  Synthetic Finance DB – augmented version
# ---------------------------------------------------------------------------
#  This generator creates a richer schema whose data ultimately allows a
#  multi-hop derivation of the same answer as in the basic environment, while
#  introducing additional tables / rows that can mis-lead a naïve agent.
#
#  Schema (ER-style, PK underlined)
#  -------------------------------
#  companies
#      company_id INTEGER  PK
#      company_name TEXT UNIQUE
#      country      TEXT
#      sector       TEXT
#
#  calendar_years
#      year_id  INTEGER PK
#      year     INTEGER UNIQUE  -- e.g. 2015
#
#  fx_transaction_stats
#      stat_id         INTEGER PK
#      company_id      INTEGER  FK→companies(company_id)
#      year_id         INTEGER  FK→calendar_years(year_id)
#      category        TEXT     -- e.g. "direct", "derivative", "hedge_error"
#      amount_millions INTEGER
#
#  comment:  The authoritative numbers required to answer the target question
#  are stored with category = 'direct'.  Additional noise rows using other
#  categories are inserted to increase search complexity.
# ---------------------------------------------------------------------------


# ----------------------------------------------------------------------------
#  Helper functions
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name  TEXT UNIQUE NOT NULL,
            country       TEXT,
            sector        TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS calendar_years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_transaction_stats (
            stat_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            year_id         INTEGER NOT NULL,
            category        TEXT NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(company_id)  REFERENCES companies(company_id),
            FOREIGN KEY(year_id)     REFERENCES calendar_years(year_id)
        )
        """
    )

    # Helpful indexes for performance when the table gets large
    cur.execute("CREATE INDEX IF NOT EXISTS idx_fx_company_year ON fx_transaction_stats(company_id, year_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_fx_category      ON fx_transaction_stats(category)")

    conn.commit()


def _insert_rows(cur: sqlite3.Cursor, table: str, columns: List[str], rows: List[Tuple]):
    placeholders = ", ".join(["?"] * len(columns))
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    cur.executemany(sql, rows)


def populate_reference_tables(conn: sqlite3.Connection):
    """Populate companies and calendar_years lookup tables."""

    companies = [
        ("AES Corporation", "United States", "Utilities"),
        ("Chile", "Chile", "Geographic Segment"),
        ("Colombia", "Colombia", "Geographic Segment"),
        ("Mexico", "Mexico", "Geographic Segment"),
        ("Philippines", "Philippines", "Geographic Segment"),
        ("United Kingdom", "United Kingdom", "Geographic Segment"),
        ("Argentina", "Argentina", "Geographic Segment"),
        ("Other", "N/A", "Misc")
    ]

    years = [2012, 2013, 2014, 2015, 2016]

    cur = conn.cursor()
    _insert_rows(cur, "companies", ["company_name", "country", "sector"], companies)
    _insert_rows(cur, "calendar_years", ["year"], [(y,) for y in years])
    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, key_col: str, key_val):
    cur.execute(f"SELECT rowid FROM {table} WHERE {key_col} = ?", (key_val,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Value '{key_val}' not found in table '{table}'.")
    return row[0]


def populate_fx_stats(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper lambdas to translate names/years → surrogate IDs
    company_id = lambda name: _get_id(cur, "companies", "company_name", name)
    year_id = lambda yr:  _get_id(cur, "calendar_years", "year", yr)

    # 1. Authoritative 'direct' fx stats (values from the markdown table)
    authoritative_rows = [
        # AES Corporation (critical rows)
        (company_id("AES Corporation"), year_id(2014), "direct", -34),
        (company_id("AES Corporation"), year_id(2015), "direct", -31),
        (company_id("AES Corporation"), year_id(2016), "direct", -50),

        # Other companies – a handful of rows for realism
        (company_id("Chile"),          year_id(2014), "direct", -30),
        (company_id("Chile"),          year_id(2015), "direct", -18),
        (company_id("Chile"),          year_id(2016), "direct",  -9),

        (company_id("Argentina"),      year_id(2014), "direct",  66),
        (company_id("Argentina"),      year_id(2015), "direct", 124),
        (company_id("Argentina"),      year_id(2016), "direct",  37),
    ]

    # 2. Noise rows: other categories or years that look tempting but are not
    #    relevant for answering the *direct* fx gain/loss question.
    noise_rows = [
        # Derivative gains for AES Corporation – significant but irrelevant
        (company_id("AES Corporation"), year_id(2014), "derivative", 172),
        (company_id("AES Corporation"), year_id(2015), "derivative", 247),
        (company_id("AES Corporation"), year_id(2016), "derivative",  17),

        # Hedging errors – misleading category
        (company_id("AES Corporation"), year_id(2015), "hedge_error", -7),

        # Random data for another segment
        (company_id("Colombia"),        year_id(2015), "direct", 29),
        (company_id("Colombia"),        year_id(2014), "direct", 17),
        (company_id("Colombia"),        year_id(2016), "direct",  -8),

        # Even more noise categories for other companies
        (company_id("Chile"),           year_id(2015), "derivative",  55),
        (company_id("Argentina"),       year_id(2015), "hedge_error", -12),
    ]

    all_rows = authoritative_rows + noise_rows
    _insert_rows(cur, "fx_transaction_stats",
                 ["company_id", "year_id", "category", "amount_millions"],
                 all_rows)
    conn.commit()


# ----------------------------------------------------------------------------
#  Main entry point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create/overwrite.")
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_fx_stats(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()