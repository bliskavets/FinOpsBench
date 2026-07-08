import argparse
import sqlite3
from pathlib import Path

"""
-------------------------------------------------------------------------------
Augmented Synthetic Database Generator (STEP 5)
-------------------------------------------------------------------------------
This script creates a *richer* SQLite database than the minimal one produced in
step 2.  The goal is to make the retrieval path longer and introduce
potentially misleading data while **preserving** the ability to recover the
correct answer (114 %) through an appropriate chain of tool calls.

Schema overview
---------------
1. years
   • year_id         INTEGER   primary-key surrogate
   • calendar_year   INTEGER   unique human-readable year (e.g. 2010)

2. instruments
   • instrument_id   INTEGER   primary key
   • name            TEXT      descriptive label
   • category        TEXT      e.g. "Term Loan", "Senior Notes", etc.

3. instrument_maturities
   • entry_id        INTEGER   primary key
   • instrument_id   INTEGER   FK → instruments.instrument_id
   • year_id         INTEGER   FK → years.year_id
   • amount_thousands INTEGER  scheduled maturity in *thousands of USD*

The *total* scheduled maturity for a given calendar year is therefore the
SUM(amount_thousands) over all instrument_maturities rows that reference the
desired year.

The numeric totals for 2006 and 2010 are kept identical to the original table
(600 883 and 687 376, respectively).  Additional rows, years, and instruments
are added solely to increase complexity.
-------------------------------------------------------------------------------
"""

# ---------------------------------------------------------------------------
# Synthetic Data Definition
# ---------------------------------------------------------------------------
YEARS = [2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012]

INSTRUMENTS = [
    # instrument_id, name,                 category
    (1, "Term Loan Alpha",                "Term Loan"),
    (2, "Term Loan Beta",                 "Term Loan"),
    (3, "Term Loan Gamma",                "Term Loan"),
    (4, "Convertible Notes – LYONS",      "Convertible Notes"),
    (5, "Senior Notes – Series A",        "Senior Notes"),
    (6, "Senior Debentures – Series B",   "Senior Notes"),  # noisy instrument
    (7, "Project Finance Facility",       "Secured Loan"),  # completely irrelevant
]

# (year, instrument_id, amount_thousands)
RAW_MATURITY_ROWS = [
    # ---- 2006  (total should be 600 883) ----
    (2006, 1, 200_000),
    (2006, 2, 250_000),
    (2006, 4, 100_883),
    (2006, 5, 50_000),

    # ---- 2007  (329 493) ----
    (2007, 1, 100_000),
    (2007, 4, 129_493),
    (2007, 5, 100_000),

    # ---- 2008  (245 257) ----
    (2008, 2, 145_257),
    (2008, 6, 100_000),

    # ---- 2009  (361 449) ----
    (2009, 2, 161_449),
    (2009, 4, 100_000),
    (2009, 6, 100_000),

    # ---- 2010  (687 376) ----
    (2010, 1, 250_000),
    (2010, 3, 200_000),
    (2010, 4, 87_376),
    (2010, 5, 150_000),

    # ---- Noise for later years (irrelevant) ----
    (2011, 7, 500_000),
    (2012, 3, 300_000),
]


# ---------------------------------------------------------------------------
# Database Builder
# ---------------------------------------------------------------------------

def build_db(db_path: str):
    """Create the SQLite database and populate it with augmented data."""
    # Ensure parent directory exists if a nested path is supplied.
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any pre-existing tables so the script is idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS instrument_maturities;
        DROP TABLE IF EXISTS instruments;
        DROP TABLE IF EXISTS years;
        """
    )

    # Create tables.
    cur.execute(
        """
        CREATE TABLE years (
            year_id       INTEGER PRIMARY KEY,
            calendar_year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE instruments (
            instrument_id INTEGER PRIMARY KEY,
            name          TEXT NOT NULL,
            category      TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE instrument_maturities (
            entry_id          INTEGER PRIMARY KEY,
            instrument_id     INTEGER NOT NULL,
            year_id           INTEGER NOT NULL,
            amount_thousands  INTEGER NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id),
            FOREIGN KEY (year_id)       REFERENCES years(year_id)
        );
        """
    )

    # Populate years table.
    cur.executemany(
        "INSERT INTO years (calendar_year) VALUES (?)",
        [(y,) for y in YEARS],
    )

    # Map calendar_year → year_id for FK insertion.
    cur.execute("SELECT year_id, calendar_year FROM years")
    year_id_lookup = {yr: yr_id for yr_id, yr in cur.fetchall()}

    # Populate instruments table.
    cur.executemany(
        "INSERT INTO instruments (instrument_id, name, category) VALUES (?, ?, ?)",
        INSTRUMENTS,
    )

    # Populate instrument_maturities table.
    maturity_rows_with_fk = [
        (instrument_id, year_id_lookup[year], amount)
        for (year, instrument_id, amount) in RAW_MATURITY_ROWS
    ]
    cur.executemany(
        """
        INSERT INTO instrument_maturities (instrument_id, year_id, amount_thousands)
        VALUES (?, ?, ?)
        """,
        maturity_rows_with_fk,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entry-Point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
