import argparse
import os
import sqlite3
from typing import Dict, Any

##############################################
# Helper utilities
##############################################

def _clean_to_float(value: str) -> float:
    """Convert a string that may include $ , ( ) or commas to float."""
    cleaned = (
        value.replace("$", "")
        .replace(",", "")
        .replace("(", "-")
        .replace(")", "")
        .strip()
    )
    return float(cleaned)


def _execute_many(conn: sqlite3.Connection, statement: str, rows: list[tuple[Any, ...]]):
    cur = conn.cursor()
    cur.executemany(statement, rows)
    conn.commit()

##############################################
# Schema creation
##############################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Basic reference tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY,
            company_name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS earnings_categories (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cost_centers (
            cost_center_id INTEGER PRIMARY KEY,
            cost_center_name TEXT UNIQUE NOT NULL
        )
        """
    )

    # Fact tables  -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS earnings (
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id),
            FOREIGN KEY(category_id) REFERENCES earnings_categories(category_id),
            PRIMARY KEY(company_id, year, category_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_compensation (
            company_id INTEGER NOT NULL,
            cost_center_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            cost REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id),
            FOREIGN KEY(cost_center_id) REFERENCES cost_centers(cost_center_id),
            PRIMARY KEY(company_id, cost_center_id, year)
        )
        """
    )

    # A view that aggregates stock-based compensation across cost centers
    cur.execute("DROP VIEW IF EXISTS v_total_stock_comp")
    cur.execute(
        """
        CREATE VIEW v_total_stock_comp AS
        SELECT company_id, year, SUM(cost) AS total_cost
        FROM stock_compensation
        GROUP BY company_id, year
        """
    )

    conn.commit()

##############################################
# Data population helpers
##############################################

def populate_reference_tables(conn: sqlite3.Connection):
    companies = [
        (1, "PPG Industries"),
        (2, "ACME Corp"),
        (3, "Globex Inc"),
    ]

    categories = [
        (1, "interest income"),
        (2, "royalty income"),
        (3, "share of net earnings (loss) of equity affiliates"),
        (4, "gain on sale of assets"),
        (5, "other"),
        # Add some distracting categories
        (6, "interest expense"),
        (7, "foreign exchange gain"),
    ]

    cost_centers = [
        (1, "Corporate"),
        (2, "Americas"),
        (3, "EMEA"),
        (4, "APAC"),
    ]

    _execute_many(conn, "INSERT OR IGNORE INTO companies VALUES (?, ?)", companies)
    _execute_many(conn, "INSERT OR IGNORE INTO earnings_categories VALUES (?, ?)", categories)
    _execute_many(conn, "INSERT OR IGNORE INTO cost_centers VALUES (?, ?)", cost_centers)


def populate_earnings(conn: sqlite3.Connection):
    """Insert synthetic earnings data for multiple companies (mostly noise)."""
    earnings_rows = []

    # Helper map category name -> id
    cur = conn.cursor()
    cat_map = {
        name: cid for cid, name in cur.execute("SELECT category_id, category_name FROM earnings_categories")
    }

    def add(company_id: int, year: int, cat: str, amount: str):
        earnings_rows.append((company_id, year, cat_map[cat], _clean_to_float(amount)))

    # Data for target company PPG Industries (company_id = 1)
    ppg_earnings: Dict[int, Dict[str, str]] = {
        2010: {
            "interest income": "$ 34",
            "royalty income": "58",
            "share of net earnings (loss) of equity affiliates": "45",
            "gain on sale of assets": "8",
            "other": "69",
        },
        2009: {
            "interest income": "$ 28",
            "royalty income": "45",
            "share of net earnings (loss) of equity affiliates": "-5",
            "gain on sale of assets": "36",
            "other": "74",
        },
        2008: {
            "interest income": "$ 26",
            "royalty income": "52",
            "share of net earnings (loss) of equity affiliates": "3",
            "gain on sale of assets": "23",
            "other": "61",
        },
    }

    for yr, cats in ppg_earnings.items():
        for cat_name, amt in cats.items():
            add(1, yr, cat_name, amt)

    # Add some noisy earnings for other companies (random believable numbers)
    noise_data = {
        2: {  # ACME Corp
            2010: {"interest income": "$ 102", "other": "40"},
            2009: {"interest income": "$ 120", "other": "55"},
        },
        3: {  # Globex Inc
            2010: {"interest income": "$ 60", "other": "22", "interest expense": "-12"},
            2009: {"interest income": "$ 65", "other": "25", "foreign exchange gain": "3"},
        },
    }

    for comp_id, years in noise_data.items():
        for yr, cats in years.items():
            for cat_name, amt in cats.items():
                add(comp_id, yr, cat_name, amt)

    _execute_many(
        conn,
        "INSERT OR REPLACE INTO earnings (company_id, year, category_id, amount) VALUES (?,?,?,?)",
        earnings_rows,
    )


def populate_stock_comp(conn: sqlite3.Connection):
    """Insert stock-based compensation cost split by cost center."""
    rows = []
    # For PPG Industries (company_id = 1)
    ppg_stock_costs = {
        2010: 52,
        2009: 34,
        2008: 33,
    }
    # Split the total cost arbitrarily over 4 cost centers (sums still match totals above)
    for yr, total in ppg_stock_costs.items():
        # Split: 40% Corporate, 25% Americas, 20% EMEA, 15% APAC
        splits = [0.4, 0.25, 0.2, 0.15]
        for cc_id, ratio in zip(range(1, 5), splits):
            rows.append((1, cc_id, yr, round(total * ratio, 2)))

    # Add noise for other companies
    acme_stock = {2010: 30, 2009: 28}
    for yr, total in acme_stock.items():
        # ACME has two cost centers only
        for cc_id, ratio in zip([1, 2], [0.6, 0.4]):
            rows.append((2, cc_id, yr, round(total * ratio, 2)))

    globex_stock = {2010: 45, 2009: 40}
    for yr, total in globex_stock.items():
        for cc_id, ratio in zip([1, 2, 3], [0.5, 0.3, 0.2]):
            rows.append((3, cc_id, yr, round(total * ratio, 2)))

    _execute_many(
        conn,
        "INSERT OR REPLACE INTO stock_compensation (company_id, cost_center_id, year, cost) VALUES (?,?,?,?)",
        rows,
    )

##############################################
# Main entry point
##############################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Location where the DB should be written.",
    )
    args = parser.parse_args()

    # If the target file already exists – remove it (repeatability)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_earnings(conn)
        populate_stock_comp(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
