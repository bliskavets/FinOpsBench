import argparse
import os
import sqlite3
from datetime import datetime

"""
This *augmented* synthetic-database generator builds a noticeably more
complex schema than the minimal one.  Irrelevant entities / rows are
added to make tool-calling reasoning harder while **keeping the path to
the correct answer fully intact**.

High-level model
================
• Multiple companies (only one of them – "Analog Devices" – is relevant).
• Multiple expense types (only one of them – "Amortization – Intangibles"
  – is relevant).
• A split between  historical and forecast data; forecasts are stored in
  thousands of currency *units* in the original functional currency for
  each entity.  A FX-rate table enables conversion to USD.
• Additional noise tables (eg,  quarterly_forecasts, headcount) are
  inserted to distract.

Schema overview
===============
1. companies
   - company_id          INTEGER  PK
   - name                TEXT
   - functional_currency TEXT     (e.g., 'USD', 'EUR')

2. expense_types
   - expense_type_id     INTEGER PK
   - name                TEXT

3. historical_expenses
   - company_id          INTEGER  FK → companies
   - fiscal_year         INTEGER
   - expense_type_id     INTEGER  FK → expense_types
   - amount_millions_usd REAL
   PRIMARY KEY (company_id, fiscal_year, expense_type_id)

4. forecast_expenses
   - company_id          INTEGER  FK → companies
   - fiscal_year         INTEGER
   - expense_type_id     INTEGER  FK → expense_types
   - amount_thousands_local INTEGER   -- local currency units (LCU)
   PRIMARY KEY (company_id, fiscal_year, expense_type_id)

5. fx_rates
   - currency_code       TEXT
   - year               INTEGER
   - rate_to_usd         REAL      -- 1  unit of *currency_code* → ? USD
   PRIMARY KEY (currency_code, year)

6.   (noise) quarterly_forecasts   [not needed for the answer]
7.   (noise) headcount_by_region   [not needed]

Only rows strictly necessary for the answer are guaranteed to be
accurate; other rows contain realistic but irrelevant data.
"""

def create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            functional_currency TEXT NOT NULL
        );

        CREATE TABLE expense_types (
            expense_type_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE historical_expenses (
            company_id INTEGER,
            fiscal_year INTEGER,
            expense_type_id INTEGER,
            amount_millions_usd REAL NOT NULL,
            PRIMARY KEY (company_id, fiscal_year, expense_type_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (expense_type_id) REFERENCES expense_types(expense_type_id)
        );

        CREATE TABLE forecast_expenses (
            company_id INTEGER,
            fiscal_year INTEGER,
            expense_type_id INTEGER,
            amount_thousands_local INTEGER NOT NULL,
            PRIMARY KEY (company_id, fiscal_year, expense_type_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (expense_type_id) REFERENCES expense_types(expense_type_id)
        );

        CREATE TABLE fx_rates (
            currency_code TEXT,
            year INTEGER,
            rate_to_usd REAL NOT NULL,
            PRIMARY KEY (currency_code, year)
        );

        -- Noise / distraction tables ---------------
        CREATE TABLE quarterly_forecasts (
            company_id INTEGER,
            fiscal_qtr TEXT,
            expense_type_id INTEGER,
            amount_thousands_local INTEGER
        );

        CREATE TABLE headcount_by_region (
            company_id INTEGER,
            region TEXT,
            year INTEGER,
            headcount INTEGER
        );
        """
    )

def populate_reference_data(cur):
    # Companies: Analog Devices (relevant, USD); Competitor A (EUR)
    companies = [
        (1, "Analog Devices", "USD"),
        (2, "Competitor A", "EUR"),
    ]
    cur.executemany("INSERT INTO companies VALUES (?,?,?)", companies)

    # Expense types – first one is the relevant type.
    expense_types = [
        (1, "Amortization – Intangibles"),
        (2, "Depreciation"),
        (3, "R&D Expense"),
    ]
    cur.executemany("INSERT INTO expense_types VALUES (?,?)", expense_types)

    # FX rates  – trivial for USD (1.0); noisy for EUR.
    fx_rows = [
        ("USD", 2009, 1.0),
        ("USD", 2010, 1.0),
        ("EUR", 2009, 1.39),
        ("EUR", 2010, 1.33),
    ]
    cur.executemany("INSERT INTO fx_rates VALUES (?,?,?)", fx_rows)


def populate_core_data(cur):
    # Historical  expenses (in USD millions)
    historical_rows = [
        # Analog Devices – amortization (relevant)
        (1, 2007, 1, 9.2),
        (1, 2008, 1, 9.3),
        (1, 2009, 1, 7.4),  # -> needed
        # Analog Devices – depreciation (noise)
        (1, 2009, 2, 15.1),
        # Competitor A – amortization (noise)
        (2, 2009, 1, 11.0),
    ]
    cur.executemany(
        "INSERT INTO historical_expenses VALUES (?,?,?,?)", historical_rows
    )

    # Forecast  expenses – stored in **thousands of local currency units**
    forecast_rows = [
        # Analog Devices – amortization 2010/2011  (USD thousands because functional_currency=USD)
        (1, 2010, 1, 5425),  # -> needed (5.425 M USD)
        (1, 2011, 1, 1430),
        # Analog Devices – depreciation (noise)
        (1, 2010, 2, 16250),
        # Competitor A – amortization  (EUR thousands; noise)
        (2, 2010, 1, 6000),
    ]
    cur.executemany(
        "INSERT INTO forecast_expenses VALUES (?,?,?,?)", forecast_rows
    )


def populate_noise_data(cur):
    # quarterly forecasts – completely irrelevant
    q_rows = [
        (1, "2020Q1", 1, 1200),
        (1, "2020Q2", 1, 1190),
        (2, "2020Q1", 1, 1500),
    ]
    cur.executemany("INSERT INTO quarterly_forecasts VALUES (?,?,?,?)", q_rows)

    # headcount by region – irrelevant
    hc_rows = [
        (1, "Americas", 2009, 4300),
        (1, "EMEA", 2009, 2100),
        (2, "Europe", 2009, 5200),
    ]
    cur.executemany("INSERT INTO headcount_by_region VALUES (?,?,?,?)", hc_rows)


def generate_database(path: str):
    # Ensure idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_schema(cur)
    populate_reference_data(cur)
    populate_core_data(cur)
    populate_noise_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite database")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database created at {args.output}  •  {datetime.now().isoformat()}" )


if __name__ == "__main__":
    main()