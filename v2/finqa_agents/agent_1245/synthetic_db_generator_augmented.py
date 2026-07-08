import argparse
import sqlite3
import random
from datetime import date

"""
Augmented Synthetic Database Generator for the contractual-obligations scenario
-------------------------------------------------------------------------------
The goal of this *augmented* version is to make the environment noisier and
multi-hop:
    1.  The data needed to compute the answer is now **split across two tables**
        (a dimension table and a fact table).
    2.  Several *decoy* companies, fiscal years and categories are inserted so
        that an agent must filter for the correct company ("Zimmer Holdings")
        and the correct fiscal year (2002) **before** aggregating numbers.
    3.  A supporting lookup table `timeframe_dim` is added so that the timeframe
        strings the agent receives via the tools have to be resolved to an
        internal surrogate key first.

The schema (star-ish):
    company_dim
        company_id   INTEGER  PK
        name         TEXT     -- e.g. "Zimmer Holdings"

    fiscal_year_dim
        fy_id        INTEGER  PK
        fiscal_year  INTEGER  -- e.g. 2002, 2001, 2000

    timeframe_dim
        tf_id        INTEGER  PK
        code         TEXT     -- canonical, snake_case representation
                                ("total", "less_than_1_year", ...)
        description  TEXT

    category_dim
        cat_id       INTEGER  PK
        category     TEXT     -- e.g. "short-term debt", "operating leases", ...

    contractual_amount_fact
        fact_id      INTEGER  PK
        company_id   INTEGER  FK -> company_dim
        fy_id        INTEGER  FK -> fiscal_year_dim
        cat_id       INTEGER  FK -> category_dim
        tf_id        INTEGER  FK -> timeframe_dim
        amount       REAL

Only ONE factual row – the combination of
    company == "Zimmer Holdings",
    fiscal_year == 2002,
    category == "total contractual obligations",
    timeframe == "total" or "less_than_1_year" – is truly needed.
Everything else is either supportive (look-ups) or noise.
"""

# ---------------------------------------------------------------------------
# Helpers to create & populate each dimension
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        CREATE TABLE IF NOT EXISTS company_dim (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS fiscal_year_dim (
            fy_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS timeframe_dim (
            tf_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS category_dim (
            cat_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS contractual_amount_fact (
            fact_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            fy_id      INTEGER NOT NULL,
            cat_id     INTEGER NOT NULL,
            tf_id      INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            FOREIGN KEY (company_id) REFERENCES company_dim(company_id),
            FOREIGN KEY (fy_id)      REFERENCES fiscal_year_dim(fy_id),
            FOREIGN KEY (cat_id)     REFERENCES category_dim(cat_id),
            FOREIGN KEY (tf_id)      REFERENCES timeframe_dim(tf_id)
        );
        """
    )
    conn.commit()


def populate_dimensions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --- company_dim -------------------------------------------------------
    companies = [
        "Zimmer Holdings",               # our target
        "Acme Corp", "Globex Inc", "Initech", "Umbrella Co"
    ]
    cur.executemany("INSERT INTO company_dim(name) VALUES (?);", [(c,) for c in companies])

    # --- fiscal_year_dim ---------------------------------------------------
    fiscal_years = [1999, 2000, 2001, 2002, 2003]
    cur.executemany("INSERT INTO fiscal_year_dim(fiscal_year) VALUES (?);", [(y,) for y in fiscal_years])

    # --- timeframe_dim -----------------------------------------------------
    timeframes = [
        ("total",              "Total contractual amount"),
        ("less_than_1_year",   "Due in less than one year"),
        ("one_to_three_years", "Due in 1 – 3 years"),
        ("four_to_five_years", "Due in 4 – 5 years"),
        ("after_five_years",   "Due after 5 years")
    ]
    cur.executemany("INSERT INTO timeframe_dim(code, description) VALUES (?, ?);", timeframes)

    # --- category_dim ------------------------------------------------------
    categories = [
        "short-term debt",
        "operating leases",
        "minimum purchase commitments",
        "total contractual obligations",
        # plus some irrelevant ones
        "capital expenditure commitments",
        "environmental liabilities"
    ]
    cur.executemany("INSERT INTO category_dim(category) VALUES (?);", [(c,) for c in categories])

    conn.commit()


def _id_lookup(conn: sqlite3.Connection, table: str, key_col: str, value):
    cur = conn.cursor()
    cur.execute(f"SELECT ROWID FROM {table} WHERE {key_col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Lookup failed in {table} for value '{value}'")
    return row[0]


def populate_fact_table(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper lambdas
    cid = lambda name: _id_lookup(conn, "company_dim", "name", name)
    fy  = lambda year: _id_lookup(conn, "fiscal_year_dim", "fiscal_year", year)
    tf  = lambda code: _id_lookup(conn, "timeframe_dim", "code", code)
    cat = lambda category: _id_lookup(conn, "category_dim", "category", category)

    # Insert *true* data for Zimmer Holdings, FY-2002 ----------------------
    true_rows = [
        # (company, fy, category, timeframe, amount)
        ("Zimmer Holdings", 2002, "total contractual obligations", "total",            218.6),
        ("Zimmer Holdings", 2002, "total contractual obligations", "less_than_1_year", 190.0),
        # additional breakdown rows that are *not* needed for the answer but plausible
        ("Zimmer Holdings", 2002, "total contractual obligations", "one_to_three_years", 12.7),
        ("Zimmer Holdings", 2002, "total contractual obligations", "four_to_five_years", 7.3),
        ("Zimmer Holdings", 2002, "total contractual obligations", "after_five_years", 8.6),
    ]

    # Insert decoy data: same company, different fiscal years --------------
    decoy_same_company = []
    for yr in [1999, 2000, 2001, 2003]:
        total = random.uniform(150.0, 300.0)
        lt1y  = total * random.uniform(0.2, 0.9)
        decoy_same_company.extend([
            ("Zimmer Holdings", yr, "total contractual obligations", "total", total),
            ("Zimmer Holdings", yr, "total contractual obligations", "less_than_1_year", lt1y),
        ])

    # Insert decoy data: other companies, all fiscal years -----------------
    decoy_other_companies = []
    for comp in ["Acme Corp", "Globex Inc", "Initech", "Umbrella Co"]:
        for yr in [1999, 2000, 2001, 2002, 2003]:
            total = random.uniform(100.0, 400.0)
            lt1y  = total * random.uniform(0.1, 0.95)
            decoy_other_companies.extend([
                (comp, yr, "total contractual obligations", "total", total),
                (comp, yr, "total contractual obligations", "less_than_1_year", lt1y),
            ])

    # Combine and insert ----------------------------------------------------
    all_rows = true_rows + decoy_same_company + decoy_other_companies

    fact_records = [
        (cid(c), fy(y), cat(catg), tf(tframe), amt)
        for c, y, catg, tframe, amt in all_rows
    ]

    cur.executemany(
        """
        INSERT INTO contractual_amount_fact (
            company_id, fy_id, cat_id, tf_id, amount
        ) VALUES (?, ?, ?, ?, ?);
        """,
        fact_records
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite file will be created/overwritten.",
    )
    args = parser.parse_args()

    # (Re)create database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_dimensions(conn)
        populate_fact_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()