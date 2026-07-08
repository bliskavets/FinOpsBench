import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic DB generator (augmented version).

This generator introduces a star-schema like layout with several fact tables and
extra noise tables that are *not* needed for the final answer but increase the
surface area the agent has to navigate.  The essential data required to compute

    difference = balance_at_dec31_2015 – liability_2015

is still present yet it is now spread across two fact tables that reference a
shared `dim_year` dimension.
"""

_DB_DEFAULT_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension table for calendar years (allows us to reference by surrogate id)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_year (
            year_id     INTEGER PRIMARY KEY,
            calendar_year INTEGER NOT NULL UNIQUE,
            comment        TEXT
        );
        """
    )

    # Fact table that stores the reconciliation schedule metrics (one row per
    # metric per year)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_utr_balance (
            balance_id INTEGER PRIMARY KEY,
            year_id    INTEGER NOT NULL,
            metric     TEXT    NOT NULL,   -- e.g., balance_dec31, additions_current_year
            amount_mil INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES dim_year(year_id)
        );
        """
    )

    # Fact table for the liability disclosure numbers
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_utr_liability (
            liability_id INTEGER PRIMARY KEY,
            year_id      INTEGER NOT NULL,
            liability_type TEXT NOT NULL,  -- e.g., effective_tax_rate_impact, total
            amount_mil   INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES dim_year(year_id)
        );
        """
    )

    # Additional noise tables -------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_country (
            country_id INTEGER PRIMARY KEY,
            iso_code   TEXT UNIQUE,
            country_name TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_share_repurchase (
            repurchase_id INTEGER PRIMARY KEY,
            year_id       INTEGER NOT NULL,
            shares_mil    REAL,
            cost_mil      REAL,
            program_name  TEXT,
            FOREIGN KEY (year_id) REFERENCES dim_year(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_random_noise (
            noise_id INTEGER PRIMARY KEY,
            year_id  INTEGER,
            noise_metric TEXT,
            value_real  REAL,
            FOREIGN KEY (year_id) REFERENCES dim_year(year_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def populate_dim_year(cur: sqlite3.Cursor):
    years = [2013, 2014, 2015, 2016]  # include one extra irrelevant year
    for y in years:
        cur.execute(
            "INSERT OR IGNORE INTO dim_year (calendar_year, comment) VALUES (?, ?);",
            (y, f"Synthetic generated row for CY{y}"),
        )


def get_year_id(cur: sqlite3.Cursor, calendar_year: int) -> int:
    cur.execute("SELECT year_id FROM dim_year WHERE calendar_year = ?;", (calendar_year,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Year {calendar_year} not found in dim_year.")
    return row[0]


def populate_fact_utr_balance(cur: sqlite3.Cursor):
    # Core reconciliation data we actually need
    balance_data = {
        2015: {
            "balance_dec31": 218,
            "additions_current_year": 31,
            "additions_prior_years": 53,
        },
        2014: {
            "balance_dec31": 191,
            "additions_current_year": 31,
            "additions_prior_years": 10,
        },
        2013: {
            "balance_dec31": 141,
        },
    }

    for year, metrics in balance_data.items():
        year_id = get_year_id(cur, year)
        for metric, amount in metrics.items():
            cur.execute(
                """
                INSERT INTO fact_utr_balance (year_id, metric, amount_mil)
                VALUES (?, ?, ?);
                """,
                (year_id, metric, amount),
            )

    # Add several irrelevant balance rows for other metrics/years
    random_metrics = [
        "reductions_prior_years",
        "settlements",
        "business_combinations",
        "currency_translation",
    ]
    for year in [2014, 2015]:
        year_id = get_year_id(cur, year)
        for metric in random_metrics:
            cur.execute(
                "INSERT INTO fact_utr_balance (year_id, metric, amount_mil) VALUES (?, ?, ?);",
                (year_id, metric, random.randint(-50, 50)),
            )


def populate_fact_utr_liability(cur: sqlite3.Cursor):
    liability_numbers = {
        2015: 180,
        2014: 154,
        2013: 141,
    }

    for year, liability in liability_numbers.items():
        year_id = get_year_id(cur, year)
        cur.execute(
            """
            INSERT INTO fact_utr_liability (year_id, liability_type, amount_mil)
            VALUES (?, 'effective_tax_rate_impact', ?);
            """,
            (year_id, liability),
        )

        # Insert a distracting second liability type with a different amount
        cur.execute(
            """
            INSERT INTO fact_utr_liability (year_id, liability_type, amount_mil)
            VALUES (?, 'total_liability', ?);
            """,
            (year_id, liability + random.randint(5, 40)),
        )


def populate_noise_tables(cur: sqlite3.Cursor):
    # Countries
    countries = [
        ("US", "United States"),
        ("GB", "United Kingdom"),
        ("DE", "Germany"),
    ]
    for iso, name in countries:
        cur.execute(
            "INSERT OR IGNORE INTO dim_country (iso_code, country_name) VALUES (?, ?);",
            (iso, name),
        )

    # Share repurchase noise
    for year in [2014, 2015]:
        year_id = get_year_id(cur, year)
        cur.execute(
            """
            INSERT INTO fact_share_repurchase (year_id, shares_mil, cost_mil, program_name)
            VALUES (?, ?, ?, ?);
            """,
            (
                year_id,
                random.uniform(10, 30),  # shares
                random.uniform(800, 2500),  # cost in millions
                "2014 Repurchase Program" if year == 2014 else "2012 Repurchase Program",
            ),
        )

    # Random noise metrics
    metrics = ["alpha", "beta", "gamma", "delta"]
    for _ in range(40):
        year_id = get_year_id(cur, random.choice([2013, 2014, 2015, 2016]))
        cur.execute(
            "INSERT INTO fact_random_noise (year_id, noise_metric, value_real) VALUES (?, ?, ?);",
            (
                year_id,
                random.choice(metrics),
                random.uniform(-1000, 1000),
            ),
        )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        cur = conn.cursor()
        populate_dim_year(cur)
        populate_fact_utr_balance(cur)
        populate_fact_utr_liability(cur)
        populate_noise_tables(cur)
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default=_DB_DEFAULT_PATH,
        help="Path where the sqlite DB will be saved.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
