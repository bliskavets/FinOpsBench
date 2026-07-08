import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (Augmented Version)
------------------------------------------------
This script creates a *richer* SQLite database that contains the information
necessary to solve the original task (compute the ratio of rental expense net
of sub-lease income in 2005 vs 2004) but buries that information in a more
complex schema with extra tables, mixed measurement units, and plentiful
irrelevant data.

Schema Overview
---------------
1. metrics
   id         INTEGER  PK
   name       TEXT     UNIQUE            -- e.g. "rental_expense_net"
   category   TEXT                       -- e.g. "expense", "revenue" (purely decoy)

2. metric_values
   id         INTEGER  PK
   metric_id  INTEGER  FK -> metrics(id)
   year       INTEGER
   value      REAL                      -- numeric value (unit defined separately)
   unit       TEXT                      -- 'thousand', 'million', 'billion'
   currency   TEXT                      -- ISO currency code ("USD", "EUR", etc.)

3. unit_conversions
   unit            TEXT  PK            -- canonical unit name
   to_million_mul  REAL               -- multiply *value* by this to convert to millions

Additional decoy tables (companies, exchange_rates) are included to introduce
possible distractions for autonomous agents but are *not* required to answer
the target question.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Ensure idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS exchange_rates;
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS metric_values;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS unit_conversions;
        """
    )

    # Core tables
    cur.execute(
        """
        CREATE TABLE metrics (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL NOT NULL,
            unit       TEXT NOT NULL,
            currency   TEXT NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        )
        """
    )

    # Simple table for unit conversion factors → millions
    cur.execute(
        """
        CREATE TABLE unit_conversions (
            unit TEXT PRIMARY KEY,
            to_million_mul REAL NOT NULL
        )
        """
    )

    # Decoy tables -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker      TEXT UNIQUE,
            legal_name  TEXT,
            sector      TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE exchange_rates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            currency    TEXT,
            year        INTEGER,
            usd_rate    REAL        -- units: local currency per 1 USD
        )
        """
    )

    # -----------------------------------------------------------------------
    # Populate core reference data
    # -----------------------------------------------------------------------
    unit_rows = [
        ("thousand", 0.001),
        ("million", 1.0),
        ("billion", 1000.0),
    ]
    cur.executemany(
        "INSERT INTO unit_conversions (unit, to_million_mul) VALUES (?, ?)",
        unit_rows,
    )

    # Insert metrics
    metric_names = [
        ("rental_expense_net", "expense"),
        ("total_revenue", "revenue"),
        ("long_term_debt", "liability"),
        ("advertising_expense", "expense"),
        ("research_and_development", "expense"),
    ]
    cur.executemany(
        "INSERT INTO metrics (name, category) VALUES (?, ?)", metric_names
    )

    # Fetch metric_id mapping for convenience
    cur.execute("SELECT id, name FROM metrics")
    id_map = {name: mid for (mid, name) in cur.fetchall()}

    # Insert *true* values for the target metric (note mixed units!)
    true_metric_values = [
        # value, unit pairs correspond to scenario text values
        (id_map["rental_expense_net"], 2003, 223, "million", "USD"),
        (id_map["rental_expense_net"], 2004, 217000, "thousand", "USD"),  # 217,000 thousand == 217 million
        (id_map["rental_expense_net"], 2005, 254, "million", "USD"),
    ]

    # Decoy metric values (various units & currencies)
    decoy_values = [
        (id_map["total_revenue"], 2004, 32, "billion", "USD"),
        (id_map["total_revenue"], 2005, 34.5, "billion", "USD"),
        (id_map["long_term_debt"], 2005, 4.033, "billion", "USD"),
        (id_map["advertising_expense"], 2004, 150, "million", "EUR"),
        (id_map["advertising_expense"], 2005, 180, "million", "EUR"),
        (id_map["research_and_development"], 2005, 90000, "thousand", "USD"),
    ]

    cur.executemany(
        """
        INSERT INTO metric_values (metric_id, year, value, unit, currency)
        VALUES (?, ?, ?, ?, ?)
        """,
        true_metric_values + decoy_values,
    )

    # Populate decoy company and exchange-rate data
    companies = [
        ("ABC", "ABC Technologies Inc.", "Technology"),
        ("XYZ", "XYZ Global Holdings", "Industrial"),
        ("MNO", "MNO Retail Corp.", "Consumer Discretionary"),
    ]
    cur.executemany(
        "INSERT INTO companies (ticker, legal_name, sector) VALUES (?, ?, ?)",
        companies,
    )

    exchange_rates = [
        ("EUR", 2004, 0.80),
        ("EUR", 2005, 0.83),
        ("JPY", 2005, 110.2),
    ]
    cur.executemany(
        "INSERT INTO exchange_rates (currency, year, usd_rate) VALUES (?, ?, ?)",
        exchange_rates,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()
    build_database(db_path)
    print(f"Augmented synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
