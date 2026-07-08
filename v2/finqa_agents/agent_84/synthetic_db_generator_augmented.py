import argparse
import os
import sqlite3
from random import randint, uniform, choice, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a richer SQLite database than the one
created in step-1.  The schema is purposely decomposed into several tables so
that an agent must perform multiple lookup hops (and sometimes a currency
conversion) to obtain the needed 2014 sales figures for Firth Rixson and
Tital.

Schema (ER-style overview)
==========================
companies(id PK, name TEXT UNIQUE, country TEXT, acquisition_date TEXT)

sales_reports(id PK, company_id FK -> companies.id,
              year INTEGER, amount REAL, currency_code TEXT)
    – contains the raw yearly sales amounts reported by each company in the
      original (local) currency.

currency_rates(currency_code TEXT, year INTEGER, usd_rate REAL,
               PRIMARY KEY(currency_code, year))
    – maps one unit of the given currency to USD for the specified year.

segments(id PK, name TEXT UNIQUE)
company_segments(company_id FK -> companies.id,
                 segment_id FK -> segments.id,
                 share REAL)
    – *distractor* tables that are **not** needed to answer the target
      question but add noise to the DB.

financial_metrics(id PK, name TEXT UNIQUE)
company_financials(company_id, year, metric_id, value REAL)
    – extra, irrelevant information.

Only the entities that are *strictly necessary* to compute the correct answer
(Firth Rixson and Tital 2014 USD-denominated sales) are guaranteed to be
present and accurate; everything else is filler.
"""

# ---------------------------------------------------------------------------
# DATA CONSTANTS
# ---------------------------------------------------------------------------

COMPANIES = [
    ("Firth Rixson", "United Kingdom", "2014-11-01"),
    ("Tital", "Germany", "2015-03-01"),
    ("RTI", "United States", "2015-07-01"),  # distractor
    ("Aluminex", "Canada", "2013-05-12"),     # distractor
    ("SteelCore", "United States", "2012-09-30"), # distractor
]

# The crucial 2014 sales amounts (local currency)
SALES_DATA_CRUCIAL = [
    # company, year, amount, currency
    ("Firth Rixson", 2014, 970.0, "USD"),  # already in USD
    ("Tital", 2014, 100.0, "USD"),          # already in USD to avoid rounding noise
]

# Additional / noisy sales data ------------------------------------------------
# We random-generate some extra rows to make the DB look more realistic.

def _generate_noise_sales(existing_rows, years=(2012, 2013, 2014, 2015, 2016)):
    seed(42)
    noise_rows = []
    currencies = ["USD", "EUR", "GBP", "CAD"]

    for company, *_ in COMPANIES:
        for yr in years:
            # Skip if we already have a ground-truth row for that (company, year)
            if any(r[0] == company and r[1] == yr for r in existing_rows):
                continue
            amount = round(uniform(50.0, 1200.0), 2)
            currency = choice(currencies)
            noise_rows.append((company, yr, amount, currency))
    return noise_rows

# Currency rates (local -> USD)
CURRENCY_RATES = {
    2012: {"USD": 1.0, "EUR": 1.28, "GBP": 1.62, "CAD": 0.99},
    2013: {"USD": 1.0, "EUR": 1.32, "GBP": 1.56, "CAD": 0.97},
    2014: {"USD": 1.0, "EUR": 1.33, "GBP": 1.65, "CAD": 0.91},
    2015: {"USD": 1.0, "EUR": 1.11, "GBP": 1.53, "CAD": 0.78},
    2016: {"USD": 1.0, "EUR": 1.10, "GBP": 1.36, "CAD": 0.76},
}

SEGMENTS = [
    "Aerospace", "Defense", "Transportation", "Energy", "Packaging"
]

FINANCIAL_METRICS = [
    "employees", "ebitda", "capex"
]

# ---------------------------------------------------------------------------
# DB BUILD LOGIC
# ---------------------------------------------------------------------------

def build_database(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # If a previous DB exists, wipe it to ensure a clean deterministic build
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # -- Companies -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            country TEXT,
            acquisition_date TEXT
        )
        """
    )

    # -- Sales reports -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE sales_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            currency_code TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    # -- Currency rates ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE currency_rates (
            currency_code TEXT NOT NULL,
            year INTEGER NOT NULL,
            usd_rate REAL NOT NULL,
            PRIMARY KEY(currency_code, year)
        )
        """
    )

    # -- Irrelevant but noisy tables ----------------------------------------
    cur.execute("""CREATE TABLE segments (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)""")
    cur.execute(
        """CREATE TABLE company_segments (
                company_id INTEGER, segment_id INTEGER, share REAL,
                FOREIGN KEY(company_id) REFERENCES companies(id),
                FOREIGN KEY(segment_id) REFERENCES segments(id)
            )"""
    )

    cur.execute("""CREATE TABLE financial_metrics (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)""")
    cur.execute(
        """CREATE TABLE company_financials (
                company_id INTEGER, year INTEGER, metric_id INTEGER, value REAL,
                FOREIGN KEY(company_id) REFERENCES companies(id),
                FOREIGN KEY(metric_id) REFERENCES financial_metrics(id)
            )"""
    )

    # -----------------------------------------------------------------------
    # INSERT DATA
    # -----------------------------------------------------------------------

    # Companies
    cur.executemany(
        "INSERT INTO companies(name, country, acquisition_date) VALUES (?,?,?)",
        COMPANIES,
    )

    # Helper: map company name -> id
    cur.execute("SELECT id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # Currency rates
    rows_rates = [
        (code, yr, rate)
        for yr, mapping in CURRENCY_RATES.items()
        for code, rate in mapping.items()
    ]
    cur.executemany(
        "INSERT INTO currency_rates(currency_code, year, usd_rate) VALUES (?,?,?)",
        rows_rates,
    )

    # Sales data (crucial + noise)
    sales_rows = SALES_DATA_CRUCIAL + _generate_noise_sales(SALES_DATA_CRUCIAL)
    sales_rows_sql = [
        (company_id_map[c], yr, amt, curcode)
        for c, yr, amt, curcode in sales_rows
    ]
    cur.executemany(
        "INSERT INTO sales_reports(company_id, year, amount, currency_code) VALUES (?,?,?,?)",
        sales_rows_sql,
    )

    # Segments (noise only)
    cur.executemany("INSERT INTO segments(name) VALUES (?)", [(s,) for s in SEGMENTS])
    cur.execute("SELECT id, name FROM segments")
    segment_id_map = {name: sid for sid, name in cur.fetchall()}

    # Randomly link companies to segments
    for cname, *_ in COMPANIES:
        cid = company_id_map[cname]
        for seg_name in SEGMENTS:
            share = round(uniform(0, 1), 2)
            if share < 0.15:  # only create sparse links
                continue
            cur.execute(
                "INSERT INTO company_segments(company_id, segment_id, share) VALUES (?,?,?)",
                (cid, segment_id_map[seg_name], share),
            )

    # Financial metrics (noise)
    cur.executemany("INSERT INTO financial_metrics(name) VALUES (?)", [(m,) for m in FINANCIAL_METRICS])
    cur.execute("SELECT id, name FROM financial_metrics")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    # Random metrics values
    for cname, *_ in COMPANIES:
        cid = company_id_map[cname]
        for yr in (2013, 2014, 2015):
            for m in FINANCIAL_METRICS:
                value = randint(50, 5000)
                cur.execute(
                    "INSERT INTO company_financials(company_id, year, metric_id, value) VALUES (?,?,?,?)",
                    (cid, yr, metric_id_map[m], value),
                )

    # Done!
    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
