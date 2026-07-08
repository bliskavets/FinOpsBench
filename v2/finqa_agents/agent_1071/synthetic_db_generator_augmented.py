import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds a noticeably more complex SQLite database
than the minimal version produced in step-2.  The goal is to introduce
additional tables, relationships and distracting data so that an agent must
perform several hops (company ➜ category ➜ metric) in order to retrieve the
figures needed for the final calculation.

Schema (high-level)
===================
1. companies   – master list of legal entities (e.g. KMP, ABC Corp.)
2. categories  – distinct financial metric categories
3. financial_metrics – fact table storing (company, category, fiscal_year, amount)
4. debt_issues – *noise* table with individual bond issues (not needed for the
                 answer but good for distraction)

Only the `financial_metrics` table is required for the computation, yet the
other tables make the DB look realistic and entice the agent to explore less
relevant paths.  Additional rows (other years / companies) are inserted to act
as red-herrings.

NOTE: Running this script will *overwrite* any existing file at the supplied
      --output path.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper data defining the content to be inserted                             #
###############################################################################

a_COMPANIES: List[Tuple[str, str]] = [
    ("KMP", "Kinder Morgan Partners, L.P."),
    ("KM", "Kinder Morgan, Inc."),               # parent company (noise)
    ("ABC", "ABC Pipeline Holdings"),            # unrelated peer (noise)
]

a_CATEGORIES: List[Tuple[str, str]] = [
    ("TOTAL_LONG_TERM_DEBT", "Total long-term debt"),
    ("CURRENT_MATURITIES_LTD", "Current maturities of long-term debt"),
    # A couple of extra categories that are irrelevant to the final answer
    ("UNAMORTIZED_DISCOUNT", "Unamortized debt discount"),
    ("CASH_AND_EQUIVALENTS", "Cash & cash equivalents"),
]

# (company_ticker, category_code, fiscal_year, amount_millions)
a_FINANCIAL_METRICS: List[Tuple[str, str, int, float]] = [
    # ----  TARGET DATA (needed for the answer) ---- #
    ("KMP", "TOTAL_LONG_TERM_DEBT",      2013, 10282.8),
    ("KMP", "CURRENT_MATURITIES_LTD",    2013,  1263.3),

    # ----  Distraction rows for the *same* company but other years ---- #
    ("KMP", "TOTAL_LONG_TERM_DEBT",      2012,  9875.4),
    ("KMP", "CURRENT_MATURITIES_LTD",    2012,   845.7),
    ("KMP", "TOTAL_LONG_TERM_DEBT",      2014, 10511.6),
    ("KMP", "CURRENT_MATURITIES_LTD",    2014,  1310.2),

    # ----  Distraction rows for *other* companies (same categories) ---- #
    ("KM",  "TOTAL_LONG_TERM_DEBT",      2013, 20350.9),
    ("KM",  "CURRENT_MATURITIES_LTD",    2013,  2150.0),
    ("ABC", "TOTAL_LONG_TERM_DEBT",      2013,  7750.0),
    ("ABC", "CURRENT_MATURITIES_LTD",    2013,   650.0),

    # ----  Completely unrelated categories (noise) ---- #
    ("KMP", "UNAMORTIZED_DISCOUNT",      2013,   -21.2),
    ("KMP", "CASH_AND_EQUIVALENTS",      2013,   450.0),
]

# Individual bond issues – *pure noise*, not referenced elsewhere
# (company_ticker, issue_description, maturity_year, coupon_rate, principal_mm)
a_DEBT_ISSUES: List[Tuple[str, str, int, float, float]] = [
    ("KMP", "9.00% Senior Notes", 2019, 9.00, 500.0),
    ("KMP", "6.00% Senior Notes", 2018, 6.00, 750.0),
    ("KM",  "5.35% Senior Notes", 2016, 5.35, 600.0),
    ("ABC", "7.25% Debentures",  2025, 7.25, 300.0),
]

###############################################################################
# SQL schema                                                                  #
###############################################################################

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE companies (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT    NOT NULL UNIQUE,
    name   TEXT    NOT NULL
);

CREATE TABLE categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);

CREATE TABLE financial_metrics (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id   INTEGER NOT NULL,
    category_id  INTEGER NOT NULL,
    fiscal_year  INTEGER NOT NULL,
    amount_mm    REAL    NOT NULL,
    FOREIGN KEY (company_id)  REFERENCES companies(id),
    FOREIGN KEY (category_id) REFERENCES categories(id)
);

CREATE TABLE debt_issues (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id       INTEGER NOT NULL,
    description      TEXT    NOT NULL,
    maturity_year    INTEGER NOT NULL,
    coupon_rate_pct  REAL    NOT NULL,
    principal_mm     REAL    NOT NULL,
    FOREIGN KEY (company_id) REFERENCES companies(id)
);

-- Indices to speed up look-ups
CREATE INDEX idx_fin_metrics_key ON financial_metrics (company_id, category_id, fiscal_year);
"""

###############################################################################
# Database build logic                                                        #
###############################################################################

def build_database(db_path: str) -> None:
    # Ensure a clean slate on every run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create schema
    cur.executescript(SCHEMA_SQL)

    # 2. Insert companies and remember mapping ticker -> id
    ticker_to_id = {}
    cur.executemany(
        "INSERT INTO companies (ticker, name) VALUES (?, ?);",
        a_COMPANIES,
    )
    conn.commit()
    cur.execute("SELECT id, ticker FROM companies;")
    for row_id, ticker in cur.fetchall():
        ticker_to_id[ticker] = row_id

    # 3. Insert categories and mapping
    code_to_id = {}
    cur.executemany(
        "INSERT INTO categories (code, description) VALUES (?, ?);",
        a_CATEGORIES,
    )
    conn.commit()
    cur.execute("SELECT id, code FROM categories;")
    for row_id, code in cur.fetchall():
        code_to_id[code] = row_id

    # 4. Insert financial metrics (fact table)
    fm_rows = [
        (
            ticker_to_id[tkr],
            code_to_id[cat],
            year,
            amount,
        )
        for (tkr, cat, year, amount) in a_FINANCIAL_METRICS
    ]
    cur.executemany(
        """
        INSERT INTO financial_metrics
              (company_id, category_id, fiscal_year, amount_mm)
        VALUES (?, ?, ?, ?);
        """,
        fm_rows,
    )

    # 5. Insert debt issues (noise)
    debt_rows = [
        (
            ticker_to_id[tkr],
            desc_,
            mat_year,
            coupon,
            principal,
        )
        for (tkr, desc_, mat_year, coupon, principal) in a_DEBT_ISSUES
    ]
    cur.executemany(
        """
        INSERT INTO debt_issues
              (company_id, description, maturity_year, coupon_rate_pct, principal_mm)
        VALUES (?, ?, ?, ?, ?);
        """,
        debt_rows,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Destination path for the generated SQLite DB (will be overwritten)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
