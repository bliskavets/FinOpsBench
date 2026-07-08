import argparse
import os
import sqlite3
from datetime import datetime

DB_DEFAULT_PATH = "synthetic_finance.db"


def create_core_schema(conn: sqlite3.Connection):
    """Create the schema with a slightly more normalized structure than the basic DB."""
    cur = conn.cursor()

    # -----------------------------------------------------------
    #   Dimension tables
    # -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_year (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL UNIQUE,
            report_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_metric_category (
            category_id   INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE,
            description   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_metric (
            metric_id     INTEGER PRIMARY KEY,
            metric_name   TEXT NOT NULL UNIQUE,      -- e.g. "net_income_noncontrolling"
            friendly_name TEXT,                      -- e.g. "Net Income Attributable to NCI"
            category_id   INTEGER,
            FOREIGN KEY(category_id) REFERENCES dim_metric_category(category_id)
        );
        """
    )

    # -----------------------------------------------------------
    #   Fact tables
    # -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_metric_value (
            year_id   INTEGER,
            metric_id INTEGER,
            amount    REAL NOT NULL,
            unit      TEXT NOT NULL,                -- e.g. "USD_MILLION", "USD_THOUSAND"
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY(year_id)   REFERENCES dim_year(year_id),
            FOREIGN KEY(metric_id) REFERENCES dim_metric(metric_id)
        );
        """
    )

    # Additional decoy tables to mislead an agent
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS goodwill_impairment (
            impairment_id INTEGER PRIMARY KEY,
            fiscal_year   INTEGER,
            asset_type    TEXT,
            amount_thousand REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_summary (
            id INTEGER PRIMARY KEY,
            fiscal_year INTEGER,
            cash_from_ops REAL,
            cash_from_investing REAL,
            cash_from_financing REAL
        );
        """
    )

    conn.commit()


def populate_year_dimension(conn: sqlite3.Connection):
    cur = conn.cursor()

    years_to_insert = [
        (1, 2007, "2007-05-31"),
        (2, 2008, "2008-05-31"),
        (3, 2009, "2009-05-31"),
        (4, 2010, "2010-05-31"),
        (5, 2011, "2011-05-31"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dim_year (year_id, fiscal_year, report_date) VALUES (?, ?, ?);",
        years_to_insert,
    )
    conn.commit()


def populate_metric_dimensions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Categories first
    categories = [
        (1, "income_statement", "Metrics from consolidated income statement"),
        (2, "balance_sheet", "Metrics from consolidated balance sheet"),
        (3, "cash_flow", "Metrics from cash flow statement"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dim_metric_category (category_id, category_name, description) VALUES (?, ?, ?);",
        categories,
    )

    # Metrics – include both useful and decoy ones
    metrics = [
        # Useful metric for the target question
        (1, "net_income_noncontrolling", "Net Income Attributable to Non-controlling Interests, net of tax", 1),
        # Decoy metrics (some may share similar wording)
        (2, "net_income_controlling", "Net Income Attributable to Controlling Interests", 1),
        (3, "goodwill_impairment", "Goodwill Impairment Charge", 1),
        (4, "trademark_impairment", "Trademark Impairment Charge", 1),
        (5, "operating_cash_flow", "Net Cash Provided by Operating Activities", 3),
        (6, "merchant_reserve_cash", "Merchant Reserve Cash Balance", 2),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dim_metric (metric_id, metric_name, friendly_name, category_id) VALUES (?, ?, ?, ?);",
        metrics,
    )
    conn.commit()


def populate_fact_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to get year_id by fiscal_year
    year_id_map = {
        row[1]: row[0] for row in cur.execute("SELECT year_id, fiscal_year FROM dim_year;")
    }

    # Core data for our target metric (values in MILLIONS USD)
    fact_rows = [
        (year_id_map[2008], 1, 8.1, "USD_MILLION"),   # metric_id 1 = net_income_noncontrolling
        (year_id_map[2009], 1, 28.9, "USD_MILLION"),
    ]

    # Add some decoy values for other metrics and/or years
    decoy_rows = [
        (year_id_map[2009], 2, 530.4, "USD_MILLION"),   # net income controlling
        (year_id_map[2009], 3, 136.8, "USD_MILLION"),   # goodwill impairment (converted to millions)
        (year_id_map[2009], 4, 10.0, "USD_MILLION"),    # trademark impairment
        (year_id_map[2010], 1, 30.5, "USD_MILLION"),
        (year_id_map[2007], 1, 5.9, "USD_MILLION"),
    ]

    all_rows = fact_rows + decoy_rows
    cur.executemany(
        "INSERT OR IGNORE INTO fact_metric_value (year_id, metric_id, amount, unit) VALUES (?, ?, ?, ?);",
        all_rows,
    )
    conn.commit()


def populate_additional_decoy_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Goodwill impairment detail – already present in basic DB, but keep it populated here too
    goodwill_rows = [
        (2009, "goodwill", 136800),
        (2009, "trademark", 10000),
        (2009, "other long-lived assets", 864),
        (2009, "total", 147664),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO goodwill_impairment (fiscal_year, asset_type, amount_thousand) VALUES (?, ?, ?);",
        goodwill_rows,
    )

    # Cash-flow summary rows for extra distraction
    cash_rows = [
        (2008, 383.0, -120.2, -50.5),
        (2009, 465.8, -300.1, -90.3),
        (2010, 500.4, -310.0, -80.2),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO cash_flow_summary (fiscal_year, cash_from_ops, cash_from_investing, cash_from_financing) VALUES (?, ?, ?, ?);",
        cash_rows,
    )
    conn.commit()


def generate_database(path: str = DB_DEFAULT_PATH):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove existing DB so generation is idempotent
    if os.path.exists(path):
        os.remove(path)

    with sqlite3.connect(path) as conn:
        # Enforce foreign-key constraints
        conn.execute("PRAGMA foreign_keys = ON;")

        create_core_schema(conn)
        populate_year_dimension(conn)
        populate_metric_dimensions(conn)
        populate_fact_values(conn)
        populate_additional_decoy_tables(conn)

        # Clean-up
        conn.execute("VACUUM;")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database for agentic evaluation.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(
        f"Augmented synthetic finance database created at {args.output} (generated on {datetime.utcnow()} UTC)"
    )