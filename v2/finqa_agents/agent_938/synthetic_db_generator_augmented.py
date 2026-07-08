import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic database generator (augmented version – *fixed*).

The previous version failed when a *basic* DB already existed because the
capitalized_costs table (coming from step-2) did **not** contain the extra
columns introduced in the augmented schema (company_id, currency_id, etc.).
SQLite kept the old schema because we used "CREATE TABLE IF NOT EXISTS".
When we later tried to INSERT the new columns, SQLite rightfully raised
`OperationalError: table … has no column named company_id`.

Solution: before creating the new (augmented) schema we explicitly drop any
pre-existing tables that might collide, guaranteeing we start from a clean
slate.  The rest of the logic remains identical.
"""

# -------------------- CONSTANTS FOR THE TARGET ANSWER -------------------- #
TARGET_COMPANY = "EOG Resources"  # the company of interest
TARGET_CATEGORY = "net capitalized costs"
TARGET_CURRENCY = "USD"
TARGET_VALUES = {
    2017: 23364494,
    2018: 25655931,
}

# Additional (distracting) companies & categories ------------------------- #
EXTRA_COMPANIES = [
    "Encore Oil Co.",
    "PetroX Inc.",
    "Green Energy Partners",
]

EXTRA_CATEGORIES = [
    "proved properties",
    "unproved properties",
    "gross capitalized costs",
    "depreciation, depletion & amortisation",
    "exploration expenses",
]

EXTRA_CURRENCIES = [
    ("CAD", "Canadian Dollar"),
    ("MXN", "Mexican Peso"),
]

YEARS = [2016, 2017, 2018, 2019]

###############################################################################
#                               SCHEMA HELPERS                                #
###############################################################################

def initialise_schema(conn: sqlite3.Connection):
    """Drop *any* prior tables then create the augmented schema."""
    cur = conn.cursor()

    # Disable FK checks while dropping – avoids ordering issues
    cur.execute("PRAGMA foreign_keys = OFF;")
    cur.executescript(
        """
        DROP TABLE IF EXISTS capitalized_costs;
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS cost_categories;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS currencies;
        """
    )
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------- Create fresh tables ---------------- #
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            company_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cost_categories (
            id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE currencies (
            id INTEGER PRIMARY KEY,
            code TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE capitalized_costs (
            company_id     INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            currency_id    INTEGER NOT NULL,
            amount         INTEGER NOT NULL,
            PRIMARY KEY (company_id, category_id, fiscal_year_id),
            FOREIGN KEY (company_id)     REFERENCES companies(id),
            FOREIGN KEY (category_id)    REFERENCES cost_categories(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY (currency_id)    REFERENCES currencies(id)
        );
        """
    )
    conn.commit()

###############################################################################
#                              INSERT HELPERS                                 #
###############################################################################

def _insert_unique(conn: sqlite3.Connection, table: str, column: str, value):
    cur = conn.cursor()
    cur.execute(f"INSERT OR IGNORE INTO {table} ({column}) VALUES (?)", (value,))
    conn.commit()
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    (row_id,) = cur.fetchone()
    return row_id


def _insert_currency(conn: sqlite3.Connection, code: str, description: str):
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO currencies (code, description) VALUES (?, ?)",
        (code, description),
    )
    conn.commit()
    cur.execute("SELECT id FROM currencies WHERE code = ?", (code,))
    (cur_id,) = cur.fetchone()
    return cur_id

###############################################################################
#                            DATA POPULATION                                  #
###############################################################################

def populate_dimensions(conn: sqlite3.Connection):
    # Companies
    all_companies = [TARGET_COMPANY] + EXTRA_COMPANIES
    company_ids = {c: _insert_unique(conn, "companies", "company_name", c) for c in all_companies}

    # Categories
    all_categories = [TARGET_CATEGORY] + EXTRA_CATEGORIES
    category_ids = {c: _insert_unique(conn, "cost_categories", "category_name", c) for c in all_categories}

    # Fiscal years
    fiscal_year_ids = {y: _insert_unique(conn, "fiscal_years", "year", y) for y in YEARS}

    # Currencies (Make sure USD is present first)
    currency_ids = {TARGET_CURRENCY: _insert_currency(conn, TARGET_CURRENCY, "US Dollar")}
    for code, desc in EXTRA_CURRENCIES:
        currency_ids[code] = _insert_currency(conn, code, desc)

    return company_ids, category_ids, fiscal_year_ids, currency_ids


def populate_fact_table(conn: sqlite3.Connection, company_ids, category_ids, fiscal_year_ids, currency_ids):
    cur = conn.cursor()

    # Insert the *correct* rows for the benchmark answer
    eog_id = company_ids[TARGET_COMPANY]
    category_id = category_ids[TARGET_CATEGORY]
    usd_id = currency_ids[TARGET_CURRENCY]
    for yr, amount in TARGET_VALUES.items():
        fy_id = fiscal_year_ids[yr]
        cur.execute(
            """
            INSERT OR REPLACE INTO capitalized_costs
            (company_id, category_id, fiscal_year_id, currency_id, amount)
            VALUES (?, ?, ?, ?, ?)
            """,
            (eog_id, category_id, fy_id, usd_id, amount),
        )

    # ---------------- Distractor rows ---------------------------------- #
    rng = random.Random(42)

    def _rand_amount(base=30_000_000):
        return int(base * rng.uniform(0.5, 1.5))

    # Other companies / categories / currencies
    for comp_name in EXTRA_COMPANIES:
        comp_id = company_ids[comp_name]
        for cat_name in EXTRA_CATEGORIES + [TARGET_CATEGORY]:  # include target cat but wrong co.
            cat_id = category_ids[cat_name]
            for yr in YEARS:
                fy_id = fiscal_year_ids[yr]
                curr_id = currency_ids[rng.choice(list(currency_ids.keys()))]
                amount = _rand_amount()
                cur.execute(
                    "INSERT OR IGNORE INTO capitalized_costs (company_id, category_id, fiscal_year_id, currency_id, amount) VALUES (?,?,?,?,?)",
                    (comp_id, cat_id, fy_id, curr_id, amount),
                )

    # Extra categories for the target company
    for cat_name in EXTRA_CATEGORIES:
        cat_id = category_ids[cat_name]
        for yr in YEARS:
            fy_id = fiscal_year_ids[yr]
            curr_id = currency_ids[rng.choice(list(currency_ids.keys()))]
            amount = _rand_amount(base=50_000_000)
            cur.execute(
                "INSERT OR IGNORE INTO capitalized_costs (company_id, category_id, fiscal_year_id, currency_id, amount) VALUES (?,?,?,?,?)",
                (eog_id, cat_id, fy_id, curr_id, amount),
            )

    conn.commit()

###############################################################################
#                                  MAIN                                       #
###############################################################################

def main(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        initialise_schema(conn)
        dims = populate_dimensions(conn)
        populate_fact_table(conn, *dims)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB (clean rebuild)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)