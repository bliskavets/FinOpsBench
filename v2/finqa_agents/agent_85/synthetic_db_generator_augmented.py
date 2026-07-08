import argparse
import os
import sqlite3
from random import uniform, randint


def generate_reporting_units(cur):
    """Insert a richer set of reporting units so that the agent must find the
    right one among decoys. Each reporting unit belongs to a business segment
    to add more columns/noise.
    """
    cur.execute(
        """
        CREATE TABLE reporting_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            segment TEXT NOT NULL,
            region TEXT NOT NULL
        )
        """
    )

    units = [
        ("Retail Brokerage", "Consumer Services", "North America"),
        ("Market Making", "Capital Markets", "Global"),
        ("Investment Banking", "Advisory", "Global"),
        ("Wealth Management", "Consumer Services", "Europe"),
        ("Asset Management", "Investment", "Asia"),
    ]
    cur.executemany(
        "INSERT INTO reporting_units (name, segment, region) VALUES (?, ?, ?)", units
    )


def generate_goodwill_amounts(cur):
    """Create detailed goodwill_amounts table with extra noise years and units."""

    cur.execute(
        """
        CREATE TABLE goodwill_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_unit_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (reporting_unit_id) REFERENCES reporting_units (id)
        )
        """
    )

    # Map unit name -> id
    cur.execute("SELECT id, name FROM reporting_units")
    id_map = {name: rid for rid, name in cur.fetchall()}

    # Core factual rows – values that matter for the answer
    core_rows = [
        (id_map["Retail Brokerage"], 2012, 1791.8),
        (id_map["Market Making"], 2012, 142.4),
        (id_map["Retail Brokerage"], 2013, 1791.8),
        (id_map["Market Making"], 2013, 2014.0),
    ]

    # Add some misleading but plausible rows for other units and years
    noisy_rows = []
    for unit_name in id_map:
        for year in [2010, 2011, 2014, 2015]:
            noisy_amount = round(uniform(50.0, 2500.0), 1)
            noisy_rows.append((id_map[unit_name], year, noisy_amount))

    cur.executemany(
        "INSERT INTO goodwill_amounts (reporting_unit_id, fiscal_year, amount_millions) VALUES (?, ?, ?)",
        core_rows + noisy_rows,
    )


def generate_financial_totals(cur):
    """A separate table with company-level aggregate metrics to require joins."""
    cur.execute(
        """
        CREATE TABLE financial_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )

    rows = [
        ("total_goodwill", 2012, 1934.2),
        ("total_goodwill", 2013, 1791.8),
    ]

    # Add distractor metrics
    metrics = ["total_assets", "net_revenue", "operating_income"]
    for year in range(2010, 2016):
        for metric in metrics:
            rows.append((metric, year, round(uniform(1000.0, 50000.0), 1)))

    cur.executemany(
        "INSERT INTO financial_totals (metric, fiscal_year, amount_millions) VALUES (?, ?, ?)",
        rows,
    )


def generate_intangible_assets(cur):
    """Another irrelevant table increasing DB surface."""
    cur.execute(
        """
        CREATE TABLE intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_unit_id INTEGER NOT NULL,
            asset_type TEXT NOT NULL,
            carrying_value REAL NOT NULL,
            FOREIGN KEY (reporting_unit_id) REFERENCES reporting_units (id)
        )
        """
    )

    asset_types = ["Trademark", "Customer List", "Software", "Licenses"]
    cur.execute("SELECT id FROM reporting_units")
    rids = [row[0] for row in cur.fetchall()]
    rows = []
    for rid in rids:
        for asset in asset_types:
            rows.append((rid, asset, round(uniform(5.0, 300.0), 2)))
    cur.executemany(
        "INSERT INTO intangible_assets (reporting_unit_id, asset_type, carrying_value) VALUES (?, ?, ?)",
        rows,
    )


def generate_db(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop if exists for idempotent behaviour
    cur.execute("DROP TABLE IF EXISTS intangible_assets")
    cur.execute("DROP TABLE IF EXISTS financial_totals")
    cur.execute("DROP TABLE IF EXISTS goodwill_amounts")
    cur.execute("DROP TABLE IF EXISTS reporting_units")

    # Generate each table
    generate_reporting_units(cur)
    generate_goodwill_amounts(cur)
    generate_financial_totals(cur)
    generate_intangible_assets(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    generate_db(args.output)