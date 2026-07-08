import argparse
import os
import sqlite3
import random

"""
This *augmented* database generator creates a richer schema than the minimal
version.  The goal is to introduce extra hops (through lookup‐tables) and a lot
of irrelevant / distracting data while keeping the information required to
answer the target question intact.

Schema overview (only the parts needed for the task are documented – there are
additional distraction tables not listed here):

1. years
   id INTEGER PK
   label TEXT  -- e.g. "2015", "thereafter"
   numeric_year INTEGER NULLABLE  -- 2015 for regular years, NULL for labels like "thereafter"

2. debt_categories
   id INTEGER PK
   name TEXT UNIQUE  -- e.g. "non-recourse", "recourse", etc.

3. debt_maturities
   id INTEGER PK
   year_id INTEGER  FK->years(id)
   category_id INTEGER  FK->debt_categories(id)
   amount_millions INTEGER  -- amount due in the given year & category

4. debt_totals
   id INTEGER PK
   category_id INTEGER  FK->debt_categories(id)
   total_amount_millions INTEGER  -- total outstanding for that category

Additional distraction tables (not required for the answer):
   * credit_facilities
   * interest_rate_derivatives
   * subsidiaries
   * swap_transactions
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _ensure_fresh_db(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* dimension tables */
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL,
            numeric_year INTEGER
        );

        CREATE TABLE debt_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        /* fact tables */
        CREATE TABLE debt_maturities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(year_id) REFERENCES years(id),
            FOREIGN KEY(category_id) REFERENCES debt_categories(id)
        );

        CREATE TABLE debt_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            total_amount_millions INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES debt_categories(id)
        );

        /* distraction / noise tables */
        CREATE TABLE credit_facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_name TEXT,
            committed_amount_millions INTEGER,
            unused_amount_millions INTEGER,
            weighted_avg_rate REAL
        );

        CREATE TABLE interest_rate_derivatives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            derivative_type TEXT,
            notional_millions INTEGER,
            fixed_rate REAL,
            expiry_year INTEGER
        );
        """
    )
    conn.commit()


def _populate_core_financials(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Dimension data
    # ------------------------------------------------------------------
    years = [
        ("2012", 2012),
        ("2013", 2013),
        ("2014", 2014),
        ("2015", 2015),
        ("2016", 2016),
        ("thereafter", None),
    ]
    cur.executemany("INSERT INTO years(label, numeric_year) VALUES(?, ?)", years)

    categories = [
        ("non-recourse",),
        ("recourse",),  # extra category to mislead naïve agents
        ("vendor-financing",),  # more noise
    ]
    cur.executemany("INSERT INTO debt_categories(name) VALUES(?)", categories)

    # Map helpers
    cur.execute("SELECT id, label FROM years")
    year_id_map = {label: _id for _id, label in cur.fetchall()}

    cur.execute("SELECT id, name FROM debt_categories")
    cat_id_map = {name: _id for _id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Fact table: debt_maturities (the numbers for non-recourse come from the
    # original scenario; other categories are filled with random but plausible
    # figures as distraction).
    # ------------------------------------------------------------------
    maturities_non_recourse = {
        "2012": 2152,
        "2013": 1389,
        "2014": 1697,
        "2015": 851,
        "2016": 2301,
        "thereafter": 7698,
    }

    debt_maturities_rows = []
    for year_label, amt in maturities_non_recourse.items():
        debt_maturities_rows.append(
            (year_id_map[year_label], cat_id_map["non-recourse"], amt)
        )

    # Add fabricated data for other categories (recourse & vendor-financing)
    for year_label in year_id_map.keys():
        if year_label == "thereafter":
            continue  # keep noise limited
        debt_maturities_rows.append(
            (
                year_id_map[year_label],
                cat_id_map["recourse"],
                random.randint(500, 3000),
            )
        )
        debt_maturities_rows.append(
            (
                year_id_map[year_label],
                cat_id_map["vendor-financing"],
                random.randint(100, 800),
            )
        )

    cur.executemany(
        "INSERT INTO debt_maturities(year_id, category_id, amount_millions) VALUES (?, ?, ?)",
        debt_maturities_rows,
    )

    # ------------------------------------------------------------------
    # Fact table: debt_totals
    # ------------------------------------------------------------------
    totals_rows = [
        (cat_id_map["non-recourse"], 16088),
        (cat_id_map["recourse"], random.randint(15000, 25000)),
        (cat_id_map["vendor-financing"], random.randint(2000, 6000)),
    ]
    cur.executemany(
        "INSERT INTO debt_totals(category_id, total_amount_millions) VALUES(?, ?)",
        totals_rows,
    )

    conn.commit()


def _populate_distraction_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # credit_facilities
    subsidiaries = [
        ("AlphaGen Power LLC", 400, 150, 6.2),
        ("Beta Renewables Inc.", 250, 50, 7.1),
        ("Gamma Hydro Partners", 500, 320, 5.9),
    ]
    cur.executemany(
        "INSERT INTO credit_facilities(subsidiary_name, committed_amount_millions, unused_amount_millions, weighted_avg_rate) VALUES(?,?,?,?)",
        subsidiaries,
    )

    # interest_rate_derivatives
    derivatives = [
        ("swap", 3600, 4.2, 2028),
        ("option", 1200, 3.1, 2021),
        ("swap", 800, 5.6, 2023),
    ]
    cur.executemany(
        "INSERT INTO interest_rate_derivatives(derivative_type, notional_millions, fixed_rate, expiry_year) VALUES(?,?,?,?)",
        derivatives,
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Main entry point
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Generate the augmented finance SQLite database."""
    _ensure_fresh_db(db_path)
    conn = sqlite3.connect(db_path)

    try:
        _create_schema(conn)
        _populate_core_financials(conn)
        _populate_distraction_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with extra complexity"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (will overwrite if exists)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
