import argparse
import sqlite3
from pathlib import Path
import random

###############################################################################
# Synthetic *augmented* database generator                                    #
#                                                                             #
# Compared with the minimal version, this generator creates a richer schema   #
# with multiple interconnected tables, extra (distracting) companies,          #
# additional obligation categories and a currencies table.  Only a subset of  #
# the data is required to ultimately answer the question, but everything is   #
# internally consistent.                                                       #
###############################################################################

# Data that is ACTUALLY needed (International Paper – IP)
IP_OBLIGATIONS = {
    # year -> category -> amount (in millions of USD)
    2008: {
        "maturities of long-term debt": 267,
        "debt obligations with right of offset": 2013,
        "lease obligations": 136,
        "purchase obligations": 1953,
        "total": 2356,
    },
    2009: {
        "maturities of long-term debt": 1300,
        "debt obligations with right of offset": 2013,
        "lease obligations": 116,
        "purchase obligations": 294,
        "total": 1710,
    },
    2010: {
        "maturities of long-term debt": 1069,
        "debt obligations with right of offset": 2013,
        "lease obligations": 101,
        "purchase obligations": 261,
        "total": 1431,
    },
    2011: {
        "maturities of long-term debt": 396,
        "debt obligations with right of offset": 2013,
        "lease obligations": 84,
        "purchase obligations": 235,
        "total": 715,
    },
    2012: {
        "maturities of long-term debt": 532,
        "debt obligations with right of offset": 2013,
        "lease obligations": 67,
        "purchase obligations": 212,
        "total": 811,
    },
    9999: {
        "maturities of long-term debt": 3056,
        "debt obligations with right of offset": 5000,
        "lease obligations": 92,
        "purchase obligations": 1480,
        "total": 9628,
    },
}

# Extra obligation categories that are *not* needed for the answer
EXTRA_CATEGORIES = [
    "maintenance capex commitments",
    "interest rate swap pay-outs",
    "environmental remediation reserves",
]

# Years tracked (add one spurious year 2007 to make things noisier)
YEARS = [2007, 2008, 2009, 2010, 2011, 2012, 9999]

# Additional companies whose data is irrelevant
ADDITIONAL_COMPANIES = [
    "Acme Industrial Holdings",
    "Globex Mining Ltd.",
    "Soylent Food Co.",
]

###############################################################################
# Helper functions                                                             #
###############################################################################

def random_amount(low: int = 50, high: int = 2500) -> float:
    """Return a random float amount with two decimal places."""
    return round(random.uniform(low, high), 2)


def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS obligations;
        DROP TABLE IF EXISTS obligation_categories;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS currencies;

        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            label TEXT NOT NULL  -- e.g. 'FY2009' or 'thereafter'
        );

        CREATE TABLE obligation_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            is_core BOOLEAN NOT NULL DEFAULT 0 -- marks categories central to disclosure
        );

        CREATE TABLE obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (category_id) REFERENCES obligation_categories(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );

        -- FX table – never actually used, but makes the DB look scarier.
        CREATE TABLE currencies (
            code TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            usd_rate REAL NOT NULL
        );
        """
    )


def seed_reference_tables(cur: sqlite3.Cursor):
    """Populate companies, fiscal years, categories, currencies."""

    # Companies
    companies = ["International Paper"] + ADDITIONAL_COMPANIES
    cur.executemany("INSERT INTO companies (name) VALUES (?)", [(c,) for c in companies])

    # Fiscal years
    for yr in YEARS:
        label = "thereafter" if yr == 9999 else f"FY{yr}"
        cur.execute(
            "INSERT INTO fiscal_years (year, label) VALUES (?, ?)", (yr, label)
        )

    # Obligation categories
    core_categories = [
        "maturities of long-term debt",
        "debt obligations with right of offset",
        "lease obligations",
        "purchase obligations",
        "total",
    ]
    all_categories = core_categories + EXTRA_CATEGORIES
    for cat in all_categories:
        is_core = 1 if cat in core_categories else 0
        cur.execute(
            "INSERT INTO obligation_categories (name, is_core) VALUES (?, ?)",
            (cat, is_core),
        )

    # FX rates table (completely irrelevant for our calculation)
    fx_rows = [
        ("USD", "U.S. Dollar", 1.0),
        ("EUR", "Euro", 1.09),
        ("JPY", "Japanese Yen", 0.0071),
    ]
    cur.executemany("INSERT INTO currencies (code, description, usd_rate) VALUES (?, ?, ?)", fx_rows)


def seed_obligations(cur: sqlite3.Cursor):
    """Insert the obligation rows for IP and for extra companies with noise."""

    # Helper – fetch IDs
    def get_id(table: str, field: str, value):
        cur.execute(f"SELECT id FROM {table} WHERE {field} = ?", (value,))
        row = cur.fetchone()
        assert row, f"Missing {value} in {table}"
        return row[0]

    # IDs for IP company
    ip_company_id = get_id("companies", "name", "International Paper")

    # Insert International Paper obligations (the truth)
    for year, cat_dict in IP_OBLIGATIONS.items():
        fiscal_id = get_id("fiscal_years", "year", year)
        for cat, amount in cat_dict.items():
            cat_id = get_id("obligation_categories", "name", cat)
            cur.execute(
                """INSERT INTO obligations
                       (company_id, category_id, fiscal_year_id, amount)
                       VALUES (?, ?, ?, ?)""",
                (ip_company_id, cat_id, fiscal_id, amount),
            )

    # Insert fake data for additional companies including extra categories
    for comp in ADDITIONAL_COMPANIES:
        comp_id = get_id("companies", "name", comp)
        for year in YEARS:
            fiscal_id = get_id("fiscal_years", "year", year)
            for cat in (["total"] + EXTRA_CATEGORIES):
                amount = random_amount()
                cat_id = get_id("obligation_categories", "name", cat)
                cur.execute(
                    "INSERT INTO obligations (company_id, category_id, fiscal_year_id, amount) VALUES (?, ?, ?, ?)",
                    (comp_id, cat_id, fiscal_id, amount),
                )

    # Insert some random obligations for IP as noise (categories that are irrelevant)
    for year in YEARS:
        fiscal_id = get_id("fiscal_years", "year", year)
        for cat in EXTRA_CATEGORIES:
            cat_id = get_id("obligation_categories", "name", cat)
            cur.execute(
                "INSERT INTO obligations (company_id, category_id, fiscal_year_id, amount) VALUES (?, ?, ?, ?)",
                (ip_company_id, cat_id, fiscal_id, random_amount()),
            )


def create_augmented_db(db_path: Path):
    """Main routine for building the augmented synthetic database."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema & seed reference tables
    create_schema(cur)
    seed_reference_tables(cur)

    # Seed the obligations fact table
    seed_obligations(cur)

    conn.commit()
    conn.close()


###############################################################################
# Entry point                                                                  #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time for determinism
    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
