import argparse
import sqlite3
import random
from pathlib import Path

"""
Synthetic Database Generator (augmented / hard version)
------------------------------------------------------
The purpose of this augmented generator is to build a significantly more
complex schema than the one used for the minimal solution so that an agent
must navigate a deeper relational structure and a larger amount of
irrelevant data.

Schema overview
---------------
1) fiscal_year
       id                INTEGER PRIMARY KEY
       year              INTEGER  -- e.g. 2010
       reporting_currency TEXT    -- "USD" for all rows (included to add noise)

2) income_statement
       id                INTEGER PRIMARY KEY
       fiscal_year_id    INTEGER  -- FK -> fiscal_year(id)
       line_item         TEXT     -- e.g. "Net Earnings (Loss)", "Revenue" …
       value_millions    REAL     -- value in millions

3) balance_sheet
       id                INTEGER PRIMARY KEY
       fiscal_year_id    INTEGER  -- FK -> fiscal_year(id)
       line_item         TEXT     -- e.g. "Total Assets", "Long-term Debt" …
       value_millions    REAL

4) cash_flow_statement   (pure distraction for the agent)
       id                INTEGER PRIMARY KEY
       fiscal_year_id    INTEGER
       line_item         TEXT
       value_millions    REAL

5) financial_ratios      (another distraction; ROA intentionally NOT stored)
       id                INTEGER PRIMARY KEY
       fiscal_year_id    INTEGER
       ratio_name        TEXT     -- e.g. "Gross Margin", "Current Ratio" …
       value_percent     REAL

The real answer (Return on Assets for 2010) is *not* stored explicitly.
Instead the agent must:
   • find fiscal_year.id for 2010
   • fetch Net Earnings (Loss) from income_statement
   • fetch Total Assets from balance_sheet
   • compute ROA

Many extra rows (additional years and items) are inserted in each table to
increase the search space and potential confusion for an automated agent.
"""

###############################################################################
# Helper functions
###############################################################################

def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS fiscal_year (
            id INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL,
            reporting_currency TEXT DEFAULT 'USD'
        );

        CREATE TABLE IF NOT EXISTS income_statement (
            id INTEGER PRIMARY KEY,
            fiscal_year_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            value_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        );

        CREATE TABLE IF NOT EXISTS balance_sheet (
            id INTEGER PRIMARY KEY,
            fiscal_year_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            value_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        );

        CREATE TABLE IF NOT EXISTS cash_flow_statement (
            id INTEGER PRIMARY KEY,
            fiscal_year_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            value_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        );

        CREATE TABLE IF NOT EXISTS financial_ratios (
            id INTEGER PRIMARY KEY,
            fiscal_year_id INTEGER NOT NULL,
            ratio_name TEXT NOT NULL,
            value_percent REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        );
        """
    )


def _insert_fiscal_years(cur: sqlite3.Cursor, years: list[int]):
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year (year) VALUES (?);",
        [(y,) for y in years],
    )


def _get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM fiscal_year WHERE year = ?;", (year,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Fiscal year {year} not found after insertion.")
    return res[0]


def _insert_income_statement(cur: sqlite3.Cursor, data: dict[int, dict[str, float]]):
    for year, items in data.items():
        fy_id = _get_year_id(cur, year)
        rows = [
            (fy_id, line, value) for line, value in items.items()
        ]
        cur.executemany(
            "INSERT INTO income_statement (fiscal_year_id, line_item, value_millions) VALUES (?,?,?);",
            rows,
        )


def _insert_balance_sheet(cur: sqlite3.Cursor, data: dict[int, dict[str, float]]):
    for year, items in data.items():
        fy_id = _get_year_id(cur, year)
        rows = [
            (fy_id, line, value) for line, value in items.items()
        ]
        cur.executemany(
            "INSERT INTO balance_sheet (fiscal_year_id, line_item, value_millions) VALUES (?,?,?);",
            rows,
        )


def _random_extra_financial_data(cur: sqlite3.Cursor, years: list[int]):
    """Populate the distraction tables with random but plausible data."""
    cash_flow_items = [
        "Operating Cash Flow",
        "Capital Expenditures",
        "Free Cash Flow",
        "Depreciation & Amortization",
    ]
    ratio_items = [
        "Gross Margin",
        "Operating Margin",
        "Current Ratio",
        "Quick Ratio",
        "Debt-to-Equity",
    ]

    for year in years:
        fy_id = _get_year_id(cur, year)

        # Cash-flow statement rows
        cash_rows = [
            (
                fy_id,
                item,
                round(random.uniform(-500, 500), 2),
            )
            for item in cash_flow_items
        ]
        cur.executemany(
            "INSERT INTO cash_flow_statement (fiscal_year_id, line_item, value_millions) VALUES (?,?,?);",
            cash_rows,
        )

        # Financial ratios (percentage values)
        ratio_rows = [
            (
                fy_id,
                ratio,
                round(random.uniform(-50, 80), 1),
            )
            for ratio in ratio_items
        ]
        cur.executemany(
            "INSERT INTO financial_ratios (fiscal_year_id, ratio_name, value_percent) VALUES (?,?,?);",
            ratio_rows,
        )

###############################################################################
# Main build function
###############################################################################

def build_augmented_db(db_path: str):
    # Ensure directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Create schema
    _create_schema(cur)

    # 2) Insert years (we add more years than actually needed to increase noise)
    years = list(range(2005, 2016))  # 2005-2015 inclusive
    _insert_fiscal_years(cur, years)

    # 3) Populate core financial data (only the necessary line items are truly accurate)
    # Accurate numbers for the target company – taken from the scenario.
    accurate_income_items = {
        2008: {"Net Earnings (Loss)": -2397, "Revenue": 6189},
        2009: {"Net Earnings (Loss)": 119, "Revenue": 6292},
        2010: {"Net Earnings (Loss)": 131, "Revenue": 6723},
        2011: {"Net Earnings (Loss)": -100, "Revenue": 6575},
        2012: {"Net Earnings (Loss)": 146, "Revenue": 6708},
    }

    accurate_balance_items = {
        2008: {"Total Assets": 4821, "Long-term Debt": 283},
        2009: {"Total Assets": 5097, "Long-term Debt": 283},
        2010: {"Total Assets": 5270, "Long-term Debt": 105},
        2011: {"Total Assets": 6069, "Long-term Debt": 1830},
        2012: {"Total Assets": 6392, "Long-term Debt": 1779},
    }

    # For other years we generate random noise so that the agent cannot rely on
    # simple SELECT min/max ordering, etc.
    for y in years:
        if y not in accurate_income_items:
            accurate_income_items[y] = {
                "Net Earnings (Loss)": round(random.uniform(-3000, 3000), 0),
                "Revenue": round(random.uniform(4000, 8000), 0),
            }
        if y not in accurate_balance_items:
            accurate_balance_items[y] = {
                "Total Assets": round(random.uniform(4000, 8000), 0),
                "Long-term Debt": round(random.uniform(50, 2500), 0),
            }

    _insert_income_statement(cur, accurate_income_items)
    _insert_balance_sheet(cur, accurate_balance_items)

    # 4) Populate noise tables
    _random_extra_financial_data(cur, years)

    conn.commit()
    conn.close()

###############################################################################
# CLI Wrapper
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path (filename) where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
