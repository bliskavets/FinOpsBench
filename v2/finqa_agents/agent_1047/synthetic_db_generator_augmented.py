import argparse
import random
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Augmented Synthetic Database Generator – Finance Scenario (Total Return)
# -----------------------------------------------------------------------------
# Goals when augmenting:
#   1.  Preserve the information necessary to answer the question about Apple
#       Inc.’s six-year cumulative TSR (2008–2013).
#   2.  Introduce extra structure (normalised tables, foreign keys) so that an
#       agent has to perform more hops / joins to obtain the required figures.
#   3.  Add plenty of irrelevant data (additional companies, indices, fiscal
#       years) to increase the search space and make the environment harder.
# -----------------------------------------------------------------------------


# -----------------------------------------------------------------------------
# Helper functions for synthetic data creation
# -----------------------------------------------------------------------------

def random_walk(start: float, steps: int) -> List[float]:
    """Generate a naive random-walk price series starting at *start* for *steps*
    periods.  Returned list length == *steps*.
    """
    prices = [start]
    for _ in range(steps - 1):
        change = random.uniform(-0.15, 0.30)  # −15 % … +30 %
        prices.append(round(prices[-1] * (1 + change), 2))
    return prices


def bulk_insert(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Convenience wrapper around executemany / commit."""
    cur.executemany(sql, rows)


# -----------------------------------------------------------------------------
# Core generator logic
# -----------------------------------------------------------------------------

APPLE_ROW = [100.0, 163.0, 250.0, 335.0, 589.0, 431.0]
APPLE_YEARS = list(range(2008, 2014))  # 2008 … 2013 inclusive


OTHER_ENTITIES = [
    ("microsoft corporation", "MSFT", "stock"),
    ("alphabet inc.", "GOOG", "stock"),
    ("amazon.com inc.", "AMZN", "stock"),
    ("s&p 500 index", "SPX", "index"),
    ("nasdaq 100 index", "NDX", "index"),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    NOT NULL UNIQUE,
            ticker       TEXT,
            category     TEXT    NOT NULL  -- stock | index | etf | etc.
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year (
            fiscal_year_id INTEGER PRIMARY KEY,
            year           INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_return (
            company_id       INTEGER NOT NULL,
            fiscal_year_id   INTEGER NOT NULL,
            value            REAL    NOT NULL,   -- dollar value of $100 invested
            PRIMARY KEY (company_id, fiscal_year_id),
            FOREIGN KEY (company_id)     REFERENCES company(company_id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(fiscal_year_id)
        );
        """
    )

    conn.commit()


def populate_companies(conn: sqlite3.Connection) -> int:
    """Insert Apple and a bunch of other entities.  Return Apple’s company_id."""
    cur = conn.cursor()

    # Ensure deterministic company list: Apple first so we can retrieve its id
    companies = [("apple inc.", "AAPL", "stock")] + OTHER_ENTITIES

    bulk_insert(
        cur,
        "INSERT OR IGNORE INTO company(name, ticker, category) VALUES (?, ?, ?);",
        companies,
    )
    conn.commit()

    # get Apple id
    cur.execute("SELECT company_id FROM company WHERE name = ?", ("apple inc.",))
    (apple_id,) = cur.fetchone()
    return apple_id


def populate_fiscal_years(conn: sqlite3.Connection):
    cur = conn.cursor()

    years = list(range(2005, 2021))  # 2005-2020 to create lots of irrelevant rows
    bulk_insert(
        cur,
        "INSERT OR IGNORE INTO fiscal_year(fiscal_year_id, year) VALUES (?, ?);",
        [(y, y) for y in years],
    )
    conn.commit()


def populate_cumulative_returns(conn: sqlite3.Connection, apple_id: int):
    cur = conn.cursor()

    # 1) Ground-truth Apple data 2008-2013 (exact values from the table)
    apple_rows = [
        (apple_id, year, value)
        for year, value in zip(APPLE_YEARS, APPLE_ROW)
    ]

    # 2) Generate synthetic noisy data for Apple for other years (2005-2020)
    random.seed(42)  # reproducible noise
    full_series = random_walk(90.0, 16)  # 2005-2020 → 16 values
    noise_rows_apple = [
        (apple_id, year, full_series[idx])
        for idx, year in enumerate(range(2005, 2021))
        if year not in APPLE_YEARS
    ]

    # 3) Generate synthetic data for all other companies / indices (2005-2020)
    other_rows: List[Tuple[int, int, float]] = []
    cur.execute("SELECT company_id FROM company WHERE company_id != ?", (apple_id,))
    other_company_ids = [r[0] for r in cur.fetchall()]
    for cid in other_company_ids:
        start_price = random.uniform(60.0, 140.0)
        series = random_walk(start_price, 16)
        other_rows.extend(
            (cid, yr, series[idx])
            for idx, yr in enumerate(range(2005, 2021))
        )

    bulk_insert(
        cur,
        """
        INSERT OR REPLACE INTO cumulative_return(company_id, fiscal_year_id, value)
        VALUES (?, ?, ?);
        """,
        apple_rows + noise_rows_apple + other_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite DB.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (overwritten).",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        apple_id = populate_companies(conn)
        populate_fiscal_years(conn)
        populate_cumulative_returns(conn, apple_id)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
