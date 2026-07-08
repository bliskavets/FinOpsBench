import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic-database generator for the finance scenario.

Compared with the basic version, the augmented database introduces:

1.   A region hierarchy so that regional groupings (e.g. *North America*) can
     be mapped to IDs and potentially nested structures.
2.   A currency/exchange-rate layer so that sales figures can be stored in
     multiple currencies/units (millions vs. billions) and later normalised
     to USD when answering questions.
3.   A fact table – consumer_packaging_sales – that stores one row per
     (year, region, currency).  Total sales for a given year must be derived
     by converting every row to USD and summing – thereby adding an extra hop
     for an agent.
4.   Noise: extra product-category tables and additional regional data which
     are *not* required for the current question but increase the search
     space for the agent.

The generator *retains* the two simple tables (total_consumer_sales and
regional_consumer_sales) from the basic version so that legacy tools don’t
break, yet the recommended tools for the augmented environment will rely on
this richer schema.
"""

###############################################################################
# Helper functions
###############################################################################


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Legacy tables (from the basic DB) – keep them untouched.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_consumer_sales (
            year   INTEGER PRIMARY KEY,
            sales  REAL               -- in millions USD
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regional_consumer_sales (
            year   INTEGER,
            region TEXT,
            sales  REAL,              -- in millions USD
            PRIMARY KEY (year, region)
        );
        """
    )

    # ------------------------------------------------------------------
    # Augmented schema.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS region (
            region_id   INTEGER PRIMARY KEY,
            region_name TEXT UNIQUE,
            parent_id   INTEGER REFERENCES region(region_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency (
            code TEXT PRIMARY KEY,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS exchange_rate (
            year          INTEGER,
            currency_code TEXT,
            rate_to_usd   REAL,               -- how many USD for 1 unit of currency
            PRIMARY KEY (year, currency_code),
            FOREIGN KEY (currency_code) REFERENCES currency(code)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS consumer_packaging_sales (
            year          INTEGER,
            region_id     INTEGER,
            amount        REAL,               -- numeric value (as given)
            unit          TEXT,               -- 'million' or 'billion'
            currency_code TEXT,
            PRIMARY KEY (year, region_id, currency_code),
            FOREIGN KEY (region_id)     REFERENCES region(region_id),
            FOREIGN KEY (currency_code) REFERENCES currency(code)
        );
        """
    )

    # Noise – other product category sales, not needed for the answer
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS industrial_packaging_sales (
            year          INTEGER,
            region_id     INTEGER,
            amount        REAL,
            unit          TEXT,
            currency_code TEXT,
            PRIMARY KEY (year, region_id, currency_code)
        );
        """
    )

    conn.commit()


###############################################################################
# Data population helpers
###############################################################################


def _insert_regions(cur):
    regions = [
        (1, "North America", None),
        (2, "Europe", None),
        (3, "Asia", None),
        (4, "Africa", None),
        (5, "South America", None),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO region (region_id, region_name, parent_id) VALUES (?, ?, ?);",
        regions,
    )


def _insert_currencies_and_rates(cur):
    currencies = [
        ("USD", "US Dollar"),
        ("EUR", "Euro"),
        ("CNY", "Chinese Yuan"),
        ("JPY", "Japanese Yen"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currency (code, description) VALUES (?, ?);",
        currencies,
    )

    # Very rough, illustrative exchange rates (rate_to_usd) for 2010-2012
    rates = []
    for year in (2010, 2011, 2012):
        rates.extend(
            [
                (year, "USD", 1.0),
                (year, "EUR", 1.2),
                (year, "CNY", 0.15),
                (year, "JPY", 0.012),
            ]
        )
    cur.executemany(
        "INSERT OR REPLACE INTO exchange_rate (year, currency_code, rate_to_usd) VALUES (?, ?, ?);",
        rates,
    )


def _insert_consumer_packaging_sales(cur):
    """Populate consumer-packaging sales for 2010-2012 (augmented form)."""

    rows = [
        # Format: (year, region_id, amount, unit, currency_code)
        # 2011 – the target year we need for the answer ---------------------
        (2011, 1, 2.5, "billion", "USD"),   # North America
        (2011, 2, 0.92, "billion", "EUR"),  # Europe
        (2011, 3, 100, "million", "USD"),   # Asia
        (2011, 4, 6, "million", "USD"),     # Africa
        # 2010 – noise ------------------------------------------------------
        (2010, 1, 2.4, "billion", "USD"),
        (2010, 2, 1.0, "billion", "EUR"),
        (2010, 3, 80, "million", "USD"),
        (2010, 5, 15, "million", "USD"),
        # 2012 – noise ------------------------------------------------------
        (2012, 1, 2.0, "billion", "USD"),
        (2012, 2, 0.9, "billion", "EUR"),
        (2012, 3, 120, "million", "USD"),
        (2012, 4, 10, "million", "USD"),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO consumer_packaging_sales
            (year, region_id, amount, unit, currency_code)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )


###############################################################################
# Legacy-table population (to stay consistent with basic DB)
###############################################################################


def _populate_legacy_tables(cur):
    total_rows = [
        (2010, 3400.0),
        (2011, 3710.0),
        (2012, 3170.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO total_consumer_sales (year, sales) VALUES (?, ?);",
        total_rows,
    )

    regional_rows = [
        (2010, "North America", 2400.0),
        (2011, "North America", 2500.0),
        (2012, "North America", 2000.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO regional_consumer_sales (year, region, sales) VALUES (?, ?, ?);",
        regional_rows,
    )


###############################################################################
# Public entry point
###############################################################################


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    _insert_regions(cur)
    _insert_currencies_and_rates(cur)
    _insert_consumer_packaging_sales(cur)
    _populate_legacy_tables(cur)

    conn.commit()


def main(output_path: str):
    # Ensure the parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
