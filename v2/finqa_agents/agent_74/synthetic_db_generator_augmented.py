import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic database generator for the financial scenario.

We complicate the schema compared with the minimal version by:
1. Introducing a dimension table for calendar years.
2. Storing the money-pool receivable / payable figures *per quarter* so that an
   agent needs to aggregate them (or call a helper tool that does it).
3. Adding an (unrelated) table with noisy cash-flow transactions to serve as a
   decoy and enlarge the search space.

The answer to the target question (percent change from 2001 to 2002) is still
obtainable by summing the quarterly amounts for the two years.
"""

# ---------------------------------------------------------------------------
# Data that matter for the target question (amounts are expressed in thousands)
# ---------------------------------------------------------------------------
TARGET_ANNUAL_AMOUNTS = {
    2001: 3812,
    2002: 18854,
    2003: -41317,
    2004: 40549,
}

# Pre-defined quarterly splits that sum exactly to the annual amounts above
TARGET_QUARTERLY_SPLITS = {
    2001: [900, 1100, 800, 1012],        # 900 + 1100 + 800 + 1012 = 3812
    2002: [4500, 5200, 4200, 4954],      # = 18 854
    2003: [-10000, -12000, -9000, -10317],  # = –41 317
    2004: [10000, 9800, 10500, 10249],      # = 40 549
}

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension table for calendar years – allows surrogate keys
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_year (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # Fact table – quarterly money-pool receivable/(payable) amounts
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_money_pool_quarterly (
            year_id INTEGER NOT NULL,
            quarter INTEGER CHECK(quarter BETWEEN 1 AND 4),
            amount_thousands REAL NOT NULL,
            PRIMARY KEY (year_id, quarter),
            FOREIGN KEY (year_id) REFERENCES dim_year(year_id)
        );
        """
    )

    # Convenience summary table (not strictly required, but may be useful)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS money_pool_summary (
            year_id INTEGER PRIMARY KEY,
            annual_amount_thousands REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES dim_year(year_id)
        );
        """
    )

    # A noisy table with unrelated cash-flow data to mislead unsophisticated agents
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_transactions (
            tx_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_date TEXT,
            amount REAL,
            description TEXT
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Populate helper
# ---------------------------------------------------------------------------

def populate_year_dimension(conn: sqlite3.Connection, years):
    cur = conn.cursor()
    for yr in years:
        cur.execute(
            "INSERT OR IGNORE INTO dim_year (fiscal_year) VALUES (?);",
            (yr,),
        )
    conn.commit()


def get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT year_id FROM dim_year WHERE fiscal_year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in dim_year table.")
    return int(row[0])


def populate_money_pool_quarterly(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert quarterly splits for the target years
    for year, quarters in TARGET_QUARTERLY_SPLITS.items():
        year_id = get_year_id(conn, year)
        for qtr, amount in enumerate(quarters, start=1):
            cur.execute(
                """
                INSERT OR REPLACE INTO fact_money_pool_quarterly
                    (year_id, quarter, amount_thousands)
                VALUES (?, ?, ?);
                """,
                (year_id, qtr, amount),
            )

        # Also insert the annual summary row
        annual_total = sum(quarters)
        cur.execute(
            "INSERT OR REPLACE INTO money_pool_summary (year_id, annual_amount_thousands) VALUES (?, ?);",
            (year_id, annual_total),
        )

    conn.commit()


def populate_noise_transactions(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Generate 200 random cash-flow transactions across several years
    random.seed(42)
    for _ in range(200):
        year = random.choice(range(1998, 2006))
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        amt = random.uniform(-50000, 50000)  # could be inflow or outflow
        desc = random.choice([
            "Customer payment",
            "Vendor invoice",
            "Debt service",
            "Equity issuance",
            "Miscellaenous adjustment",
        ])
        cur.execute(
            "INSERT INTO cash_flow_transactions (tx_date, amount, description) VALUES (?, ?, ?);",
            (f"{year}-{month:02d}-{day:02d}", amt, desc),
        )
    conn.commit()


# ---------------------------------------------------------------------------
# Build DB
# ---------------------------------------------------------------------------

def build_database(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_tables(conn)

        # We create year dimension for a wider range to add noise
        all_years = list(range(1998, 2007))
        populate_year_dimension(conn, all_years)
        populate_money_pool_quarterly(conn)
        populate_noise_transactions(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
