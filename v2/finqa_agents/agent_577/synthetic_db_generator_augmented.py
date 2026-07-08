import argparse
import sqlite3
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
This script produces an *augmented* SQLite database named (by default)
``synthetic_finance.db`` that is intentionally more elaborate than the one
created in the basic environment.  The additional structure and data are
meant to increase the reasoning depth required from an agent while keeping
all information necessary to answer the target question available (though
now spread across several tables).

Schema (overview)
=================
1. fiscal_years
      id INTEGER   PRIMARY KEY
      label TEXT   -- e.g. "2008" or "2013 and thereafter"
      year_int INTEGER  -- numeric part (NULL if not a single year)
      report_date TEXT  -- ISO date of when the report line was generated

2. lease_categories
      id INTEGER PRIMARY KEY
      name TEXT UNIQUE   -- e.g. "office", "equipment", "vehicles"

3. lease_obligations
      id INTEGER PRIMARY KEY
      fiscal_year_id INTEGER  (FK -> fiscal_years.id)
      category_id INTEGER     (FK -> lease_categories.id)
      obligation_type TEXT    -- e.g. "rent", "sublease_income", "maintenance"
      amount REAL             -- stored as + / – number (millions)

4. guarantees  (completely irrelevant to the current question but added to
   distract / add noise)
      id INTEGER PRIMARY KEY
      subsidiary TEXT
      fiscal_year_id INTEGER  (FK -> fiscal_years.id)
      guarantee_amount REAL

The rent-obligation amounts for office leases for the years 2008-2012 are
inserted exactly as in the disclosure so the correct answer (mathematical
range = 126) can still be derived, albeit via additional joins.
All other data are randomly generated, deterministic via a fixed seed so
that the build is reproducible.
"""

# ---------------------------------------------------------------------------
# Constants – the ground-truth figures required for the answer
# ---------------------------------------------------------------------------
OFFICE_RENT_OBLIGATIONS = {
    2008: 323.9,
    2009: 300.9,
    2010: 267.7,
    2011: 233.7,
    2012: 197.9,
}

# Other (distractor) years that will get random data
EXTRA_YEARS = list(range(2005, 2008)) + list(range(2013, 2018))

LEASE_CATEGORIES = [
    "office",
    "equipment",
    "vehicles",
]

OBLIGATION_TYPES = [
    "rent",
    "sublease_income",
    "maintenance",
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def random_amount(low=50.0, high=900.0):
    return round(random.uniform(low, high), 1)


def drop_tables(cur):
    # Drop in reverse dependency order just to be safe
    cur.execute("DROP TABLE IF EXISTS guarantees")
    cur.execute("DROP TABLE IF EXISTS lease_obligations")
    cur.execute("DROP TABLE IF EXISTS lease_categories")
    cur.execute("DROP TABLE IF EXISTS fiscal_years")


def create_schema(cur):
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE,
            year_int INTEGER,
            report_date TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER,
            category_id INTEGER,
            obligation_type TEXT,
            amount REAL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY(category_id)   REFERENCES lease_categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE guarantees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary TEXT,
            fiscal_year_id INTEGER,
            guarantee_amount REAL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        )
        """
    )


def populate_fiscal_years(cur):
    """Insert both the target years and extra years into fiscal_years."""
    all_years = list(OFFICE_RENT_OBLIGATIONS.keys()) + EXTRA_YEARS
    # Deduplicate and sort
    all_years = sorted(set(all_years))

    fiscal_rows = []
    for yr in all_years:
        label = str(yr)
        report_date = f"{yr}-12-31"
        fiscal_rows.append((label, yr, report_date))

    # Also add the non-numeric umbrella label "2013 and thereafter"
    fiscal_rows.append(("2013 and thereafter", 2013, "2013-12-31"))

    cur.executemany(
        "INSERT INTO fiscal_years (label, year_int, report_date) VALUES (?,?,?)",
        fiscal_rows,
    )


def populate_lease_categories(cur):
    cur.executemany(
        "INSERT INTO lease_categories (name) VALUES (?)",
        [(name,) for name in LEASE_CATEGORIES],
    )


def get_category_id(cur, name):
    row = cur.execute("SELECT id FROM lease_categories WHERE name = ?", (name,)).fetchone()
    return row[0]


def get_fiscal_year_id(cur, label):
    row = cur.execute("SELECT id FROM fiscal_years WHERE label = ?", (label,)).fetchone()
    return row[0]


def populate_lease_obligations(cur):
    # 1) Insert the *real* office rent obligations required for the answer
    office_cat_id = get_category_id(cur, "office")
    for year, amount in OFFICE_RENT_OBLIGATIONS.items():
        fy_id = get_fiscal_year_id(cur, str(year))
        cur.execute(
            """
            INSERT INTO lease_obligations
                (fiscal_year_id, category_id, obligation_type, amount)
            VALUES (?,?,?,?)
            """,
            (fy_id, office_cat_id, "rent", amount),
        )

    # 2) Insert *random* (distractor) obligations for other categories / types
    random.seed(42)  # reproducibility
    # For every fiscal year and every category produce some random obligations
    fiscal_year_ids = [row[0] for row in cur.execute("SELECT id FROM fiscal_years").fetchall()]
    category_ids = [row[0] for row in cur.execute("SELECT id FROM lease_categories").fetchall()]

    for fy in fiscal_year_ids:
        for cat in category_ids:
            for otype in OBLIGATION_TYPES:
                # Skip the real data we have already inserted (office/rent for 2008-2012)
                if (
                    otype == "rent"
                    and cat == office_cat_id
                    and get_fiscal_year_id(cur, str(cur.execute("SELECT label FROM fiscal_years WHERE id = ?", (fy,)).fetchone()[0]))
                    in [get_fiscal_year_id(cur, str(y)) for y in OFFICE_RENT_OBLIGATIONS.keys()]
                ):
                    continue
                amt = random_amount()
                # Introduce some negative values for sublease_income to mimic the sign in the source
                if otype == "sublease_income":
                    amt = -amt
                cur.execute(
                    "INSERT INTO lease_obligations (fiscal_year_id, category_id, obligation_type, amount) VALUES (?,?,?,?)",
                    (fy, cat, otype, amt),
                )


def populate_guarantees(cur):
    subsidiaries = [
        "AlphaHoldings",
        "BetaMedia",
        "GammaServices",
        "DeltaRetail",
    ]
    fiscal_year_ids = [row[0] for row in cur.execute("SELECT id FROM fiscal_years").fetchall()]
    random.seed(1337)
    rows = []
    for sub in subsidiaries:
        for fy in fiscal_year_ids:
            amount = round(random.uniform(100.0, 400.0), 1)
            rows.append((sub, fy, amount))
    cur.executemany(
        "INSERT INTO guarantees (subsidiary, fiscal_year_id, guarantee_amount) VALUES (?,?,?)",
        rows,
    )


# ---------------------------------------------------------------------------
# Main build procedure
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    drop_tables(cur)
    create_schema(cur)
    populate_fiscal_years(cur)
    populate_lease_categories(cur)
    populate_lease_obligations(cur)
    populate_guarantees(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
