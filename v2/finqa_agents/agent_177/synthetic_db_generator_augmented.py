import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

This augmented generator builds a richer SQLite schema that stores
macroeconomic interest-rate data for multiple countries and multiple
rate categories.  The information required to answer the benchmark
question (the U.S. average Federal Funds rate for 2008 and 2009) is
still present, but it is now embedded inside a broader, more detailed
dataset so that an agent must navigate additional complexity.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Create all tables needed for the augmented finance database."""

    # Countries reference table
    cur.execute("DROP TABLE IF EXISTS countries")
    cur.execute(
        """
        CREATE TABLE countries (
            code TEXT PRIMARY KEY,      -- ISO-like country code, e.g. "US"
            name TEXT NOT NULL
        )
        """
    )

    # Interest-rate types reference table
    cur.execute("DROP TABLE IF EXISTS rate_types")
    cur.execute(
        """
        CREATE TABLE rate_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,         -- e.g. "Federal Funds"
            description TEXT                   -- optional human description
        )
        """
    )

    # Main macroeconomic rates fact table
    cur.execute("DROP TABLE IF EXISTS macro_rates")
    cur.execute(
        """
        CREATE TABLE macro_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_code TEXT NOT NULL,
            year INTEGER  NOT NULL,
            rate_type_id INTEGER NOT NULL,
            avg_rate_percent REAL NOT NULL,
            FOREIGN KEY(country_code) REFERENCES countries(code),
            FOREIGN KEY(rate_type_id) REFERENCES rate_types(id),
            UNIQUE(country_code, year, rate_type_id)
        )
        """
    )


def _populate_reference_tables(cur: sqlite3.Cursor):
    """Insert reference data (countries and rate types)."""
    countries = [
        ("US", "United States"),
        ("UK", "United Kingdom"),
        ("JP", "Japan"),
        ("DE", "Germany"),
    ]
    cur.executemany("INSERT INTO countries (code, name) VALUES (?, ?)", countries)

    rate_types = [
        ("Federal Funds", "Effective Federal Funds Rate – United States"),
        ("Prime Rate", "Bank Prime Loan Rate – United States"),
        ("Discount Rate", "Federal Reserve Discount Window Primary Credit Rate"),
        ("LIBOR", "London Interbank Offered Rate"),
        ("BOE Base Rate", "Bank of England Official Bank Rate"),
        ("ECB Refi Rate", "European Central Bank Main Refinancing Operations Rate"),
    ]
    cur.executemany(
        "INSERT INTO rate_types (name, description) VALUES (?, ?)", rate_types
    )


def _rate_type_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM rate_types WHERE name = ?", (name,))
    _row = cur.fetchone()
    if _row is None:
        raise ValueError(f"Rate type '{name}' not found in reference table.")
    return int(_row[0])


def _populate_macro_rates(cur: sqlite3.Cursor):
    """Insert synthetic macro-rate data, including but not limited to the
    U.S. Federal Funds rates for 2008 & 2009 (needed for the benchmark).
    Additional rows serve as distractors.
    """

    # Helper to shorten inserts
    ff_id = _rate_type_id(cur, "Federal Funds")
    prime_id = _rate_type_id(cur, "Prime Rate")
    disc_id = _rate_type_id(cur, "Discount Rate")
    boe_id = _rate_type_id(cur, "BOE Base Rate")
    ecb_id = _rate_type_id(cur, "ECB Refi Rate")

    rows = []

    # United States – several rate categories (including relevant FF rates)
    us_ff_rates = [
        ("US", 2006, ff_id, 4.97),
        ("US", 2007, ff_id, 5.02),
        ("US", 2008, ff_id, 1.94),  # relevant earlier year
        ("US", 2009, ff_id, 0.16),  # relevant later year
        ("US", 2010, ff_id, 0.18),
        ("US", 2011, ff_id, 0.10),
    ]
    rows.extend(us_ff_rates)

    # Additional U.S. rates (distractors)
    us_prime_rates = [
        ("US", 2008, prime_id, 5.09),
        ("US", 2009, prime_id, 3.25),
        ("US", 2010, prime_id, 3.25),
    ]
    rows.extend(us_prime_rates)

    us_discount_rates = [
        ("US", 2008, disc_id, 2.50),
        ("US", 2009, disc_id, 0.50),
    ]
    rows.extend(us_discount_rates)

    # Other countries' rates (more distractors)
    uk_base_rates = [
        ("UK", 2008, boe_id, 4.52),
        ("UK", 2009, boe_id, 0.80),
        ("UK", 2010, boe_id, 0.50),
    ]
    rows.extend(uk_base_rates)

    de_ecb_rates = [
        ("DE", 2008, ecb_id, 3.98),
        ("DE", 2009, ecb_id, 1.00),
        ("DE", 2010, ecb_id, 1.00),
    ]
    rows.extend(de_ecb_rates)

    # Finally perform the insertion
    cur.executemany(
        """
        INSERT INTO macro_rates (country_code, year, rate_type_id, avg_rate_percent)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def generate_db(db_path: str):
    """Public API: create the augmented synthetic finance database."""
    # Ensure the directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_reference_tables(cur)
    _populate_macro_rates(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()