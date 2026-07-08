import argparse
import sqlite3
from itertools import product

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds on the simple database from the basic
version but introduces a more realistic (and therefore more confusing)
financial-reporting schema consisting of multiple related tables.  The goal
is to lengthen the reasoning path an agent has to take while still keeping
the ground-truth answer obtainable via the public tools defined later.

Schema overview
===============
companies               – master list of companies (Snap-on plus distractors)
calendar_years          – each row represents the 31-Dec of a calendar year
indices                 – master list of equity indices (distractors)
performance             – cumulative TSR for each company & calendar year
index_performance       – cumulative TSR for indices (irrelevant for answer)
fiscal_calendar_map     – explicit company-agnostic mapping of *fiscal* →
                           *calendar* year according to the convention used
                           in Snap-on’s report (only 2015 is non-identity)

Additional noise rows are inserted (extra companies, index data, more
calendar years) so that naïve agents have to sift through irrelevant
information.
"""

# ---------------------------------------------------------------------------
# Helper – schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS calendar_years;
        DROP TABLE IF EXISTS indices;
        DROP TABLE IF EXISTS performance;
        DROP TABLE IF EXISTS index_performance;
        DROP TABLE IF EXISTS fiscal_calendar_map;

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE calendar_years (
            calendar_year INTEGER PRIMARY KEY,
            label_date    TEXT NOT NULL     -- e.g. "31-Dec-2016"
        );

        CREATE TABLE indices (
            index_id INTEGER PRIMARY KEY,
            name     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE performance (
            company_id     INTEGER NOT NULL,
            calendar_year  INTEGER NOT NULL,
            cumulative_return REAL NOT NULL,
            PRIMARY KEY (company_id, calendar_year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (calendar_year) REFERENCES calendar_years(calendar_year)
        );

        CREATE TABLE index_performance (
            index_id      INTEGER NOT NULL,
            calendar_year INTEGER NOT NULL,
            cumulative_return REAL NOT NULL,
            PRIMARY KEY (index_id, calendar_year),
            FOREIGN KEY (index_id) REFERENCES indices(index_id),
            FOREIGN KEY (calendar_year) REFERENCES calendar_years(calendar_year)
        );

        CREATE TABLE fiscal_calendar_map (
            fiscal_year   INTEGER PRIMARY KEY,
            calendar_year INTEGER NOT NULL
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Helper – data population
# ---------------------------------------------------------------------------

def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Companies --------------------------------------------------------------
    companies = [
        (1, "Snap-on Incorporated"),
        (2, "Random Tools Corp."),
        (3, "Acme Inc."),
    ]
    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?)", companies)

    # Calendar years ---------------------------------------------------------
    for yr in range(2012, 2021):  # a few extra years as distractors
        cur.execute(
            "INSERT INTO calendar_years (calendar_year, label_date) VALUES (?, ?)",
            (yr, f"31-Dec-{yr}")
        )

    # Indices ----------------------------------------------------------------
    indices = [
        (1, "S&P 500 Industrials"),
        (2, "S&P 500"),
        (3, "Dow Jones Industrial Avg"),
    ]
    cur.executemany("INSERT INTO indices (index_id, name) VALUES (?, ?)", indices)

    conn.commit()


def populate_performance_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Authoritative Snap-on data (for calendar years 2013-2018) -------------
    snap_on_returns = {
        2013: 100.00,
        2014: 126.77,
        2015: 161.15,
        2016: 163.63,
        2017: 169.61,
        2018: 144.41,
    }
    rows = [
        (1, yr, ret) for yr, ret in snap_on_returns.items()
    ]

    # Add distractor company performance (random-ish numbers) ---------------
    import random, math
    random.seed(42)
    for company_id in (2, 3):
        for yr in range(2012, 2021):
            # generate some noisy cumulative return starting at 100
            base = 100.0 + (yr - 2012) * random.uniform(0, 20)
            fluct = random.uniform(-10, 10)
            rows.append((company_id, yr, round(base + fluct, 2)))

    cur.executemany(
        "INSERT INTO performance (company_id, calendar_year, cumulative_return) VALUES (?, ?, ?)",
        rows,
    )

    # Populate index performance (only to increase DB size) -----------------
    idx_rows = []
    for index_id in (1, 2, 3):
        for yr in range(2012, 2021):
            val = 100 + (yr - 2012) * 8 + math.sin(yr) * 3  # arbitrary
            idx_rows.append((index_id, yr, round(val, 2)))

    cur.executemany(
        "INSERT INTO index_performance (index_id, calendar_year, cumulative_return) VALUES (?, ?, ?)",
        idx_rows,
    )

    conn.commit()


def populate_fiscal_calendar_mapping(conn: sqlite3.Connection):
    """Insert the mapping fiscal_year → calendar_year according to Snap-on
    convention.  Only 2015 is a special case.  For all other years in our
    range the mapping is identity.  We add extra fiscal years as noise.
    """
    cur = conn.cursor()

    mapping_rows = []
    for fiscal in range(2012, 2021):
        if fiscal == 2015:
            mapping_rows.append((fiscal, 2014))
        else:
            mapping_rows.append((fiscal, fiscal))

    cur.executemany(
        "INSERT INTO fiscal_calendar_map (fiscal_year, calendar_year) VALUES (?, ?)",
        mapping_rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main generation routine
# ---------------------------------------------------------------------------

def generate_db(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_performance_data(conn)
        populate_fiscal_calendar_mapping(conn)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (Snap-on scenario)")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create")
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")

if __name__ == "__main__":
    main()