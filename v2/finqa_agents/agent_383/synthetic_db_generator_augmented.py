import argparse
import sqlite3
from datetime import date

"""
Augmented Synthetic Database Generator
--------------------------------------
This script builds a **richer, more relational** SQLite database that models a
subset of Humana’s 2012 acquisition of Metropolitan Health Networks as well as
unrelated distraction data.  The schema deliberately separates information
across multiple tables so that obtaining the *total current assets of
Metropolitan* requires joining or multiple look-ups via foreign-keys.

Schema
======
1. companies
   id INTEGER PK
   company_name TEXT UNIQUE

2. asset_categories
   id INTEGER PK
   category_name TEXT UNIQUE        -- e.g. "current_asset", "long_term_asset", "liability"

3. assets
   id INTEGER PK
   company_id INTEGER  -> companies(id)
   asset_name TEXT
   category_id INTEGER -> asset_categories(id)
   amount_millions REAL                -- stored in **millions** USD

4. acquisitions   (extra, not required for the final answer but useful noise)
   id INTEGER PK
   acquiring_company_id INTEGER -> companies(id)
   target_company_id    INTEGER -> companies(id)
   acquisition_date     TEXT     -- ISO date string
   total_value_millions REAL

The numbers for Metropolitan mirror the values in the original disclosure.
Additional companies and irrelevant assets are added to mislead naïve agents.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_categories (
            id INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            asset_name TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(category_id) REFERENCES asset_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            acquiring_company_id INTEGER NOT NULL,
            target_company_id INTEGER NOT NULL,
            acquisition_date TEXT NOT NULL,
            total_value_millions REAL NOT NULL,
            FOREIGN KEY(acquiring_company_id) REFERENCES companies(id),
            FOREIGN KEY(target_company_id) REFERENCES companies(id)
        );
        """
    )
    conn.commit()


def populate_reference_data(conn: sqlite3.Connection):
    """Insert lookup / reference data: companies and asset categories."""
    cur = conn.cursor()

    companies = [
        (1, "Humana Inc."),
        (2, "Metropolitan Health Networks"),  # the target company of interest
        (3, "Acme Clinic Holdings"),           # irrelevant distraction company
    ]

    # Use INSERT OR IGNORE to support repeated script calls safely
    cur.executemany(
        "INSERT OR IGNORE INTO companies (id, company_name) VALUES (?, ?);",
        companies,
    )

    categories = [
        (1, "current_asset"),
        (2, "long_term_asset"),
        (3, "liability"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO asset_categories (id, category_name) VALUES (?, ?);",
        categories,
    )
    conn.commit()


def populate_assets(conn: sqlite3.Connection):
    """Insert asset rows for both Metropolitan and a distraction company."""
    cur = conn.cursor()

    # Helper mapping for brevity
    cat_map = {
        "current_asset": 1,
        "long_term_asset": 2,
        "liability": 3,
    }

    assets_data = [
        # Metropolitan’s assets (id auto)
        (2, "cash and cash equivalents", cat_map["current_asset"], 49),
        (2, "receivables net",            cat_map["current_asset"], 28),
        (2, "other current assets",       cat_map["current_asset"], 40),
        (2, "property and equipment",     cat_map["long_term_asset"], 22),
        (2, "goodwill",                   cat_map["long_term_asset"], 569),
        (2, "other intangible assets",    cat_map["long_term_asset"], 263),
        (2, "other long-term assets",     cat_map["long_term_asset"], 1),
        (2, "current liabilities",        cat_map["liability"],      -22),
        (2, "other long-term liabilities",cat_map["liability"],      -99),

        # Distraction company – Acme Clinic Holdings
        (3, "cash",                        cat_map["current_asset"], 15),
        (3, "inventory",                   cat_map["current_asset"], 23),
        (3, "property",                    cat_map["long_term_asset"], 87),
        (3, "goodwill",                    cat_map["long_term_asset"], 150),
        (3, "current liabilities",         cat_map["liability"],      -12),
    ]

    cur.executemany(
        """
        INSERT INTO assets (company_id, asset_name, category_id, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        assets_data,
    )
    conn.commit()


def populate_acquisitions(conn: sqlite3.Connection):
    cur = conn.cursor()
    acquisitions = [
        # Humana acquires Metropolitan – mirrors the scenario
        (1, 1, 2, date(2012, 12, 21).isoformat(), 851),
        # Some irrelevant acquisition
        (2, 3, 1, date(2013, 6, 1).isoformat(), 200),
    ]
    cur.executemany(
        """
        INSERT INTO acquisitions (id, acquiring_company_id, target_company_id, acquisition_date, total_value_millions)
        VALUES (?, ?, ?, ?, ?);
        """,
        acquisitions,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_data(conn)
        populate_assets(conn)
        populate_acquisitions(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
