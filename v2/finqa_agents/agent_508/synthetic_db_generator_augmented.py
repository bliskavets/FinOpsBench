import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

"""
Augmented synthetic database generator (FIXED VERSION)
-----------------------------------------------------
The original implementation raised a UNIQUE constraint error when the file
`synthetic_finance.db` already existed (because the minimal generator may have
run beforehand).  We now make the generator **idempotent** by *deleting* any
pre-existing database file *before* creating a fresh schema.  This guarantees
that the `id` primary-key values we insert do not collide with leftovers from
an earlier run.
"""

###############################################################################
# Helper functions
###############################################################################

def daterange_months(start: datetime, end: datetime):
    """Yield month-end datetimes from *start* to *end* inclusive."""
    current = start
    while current <= end:
        # Move to last day of the current month
        next_month = current.replace(day=28) + timedelta(days=4)  # always next month
        month_end = next_month - timedelta(days=next_month.day)
        yield month_end
        # First day of following month
        current = month_end + timedelta(days=1)


def seed_indices(cur):
    indices = [
        (1, "united parcel service inc."),
        (2, "s&p 500 index"),
        (3, "dow jones transportation average"),
        (4, "nasdaq composite"),
        (5, "russell 2000"),
        (6, "ftse 100"),
        (7, "nikkei 225"),
        (8, "shanghai composite"),
        (9, "euro stoxx 50"),
        (10, "msci emerging markets"),
    ]
    cur.executemany("INSERT INTO indices(id, name) VALUES(?, ?)", indices)


def seed_price_types(cur):
    types = [
        (1, "raw"),
        (2, "rebased"),
        (3, "total_return"),
    ]
    cur.executemany("INSERT INTO price_types(id, type_name) VALUES(?, ?)", types)


def generate_price_history(base: float, months: int) -> list[float]:
    """Very simple random-walk price generator (deterministic)."""
    prices = [base]
    rng = random.Random(42)
    for _ in range(months - 1):
        change = rng.normalvariate(0, 0.03)  # ~3 % std-dev per month
        prices.append(max(1.0, prices[-1] * (1 + change)))
    return prices


def seed_prices(cur):
    start = datetime(2003, 1, 31)
    end = datetime(2009, 12, 31)
    dates = list(daterange_months(start, end))
    months_count = len(dates)

    for idx_id in range(1, 11):
        raw_base = 50.0 + idx_id * 10.0
        raw_series = generate_price_history(raw_base, months_count)
        tr_series = [v * 1.002 for v in raw_series]
        factor = 100.0 / raw_series[0]
        rebased_series = [v * factor for v in raw_series]

        for i, date in enumerate(dates):
            iso_date = date.strftime("%Y-%m-%d")
            cur.execute(
                "INSERT INTO index_prices(index_id, price_type_id, price_date, price) VALUES(?, ?, ?, ?)",
                (idx_id, 1, iso_date, raw_series[i]),
            )
            cur.execute(
                "INSERT INTO index_prices(index_id, price_type_id, price_date, price) VALUES(?, ?, ?, ?)",
                (idx_id, 2, iso_date, rebased_series[i]),
            )
            cur.execute(
                "INSERT INTO index_prices(index_id, price_type_id, price_date, price) VALUES(?, ?, ?, ?)",
                (idx_id, 3, iso_date, tr_series[i]),
            )

    # Override specific REBASED month-end prices for the S&P 500 so that they
    # exactly match the scenario table (ensures the correct final answer).
    overrides = [
        ("2004-12-31", 100.00),
        ("2005-12-31", 104.91),
        ("2006-12-31", 121.48),
    ]
    for date_str, price in overrides:
        cur.execute(
            """
            UPDATE index_prices
            SET price = ?
            WHERE index_id = 2 AND price_type_id = 2 AND price_date = ?
            """,
            (price, date_str),
        )


def seed_macro_events(cur):
    events = [
        (1, "2004-06-30", "Fed rate hike"),
        (2, "2005-08-29", "Hurricane Katrina"),
        (3, "2006-02-22", "Dubai Ports World controversy"),
    ]
    cur.executemany(
        "INSERT INTO macro_events(id, event_date, description) VALUES(?, ?, ?)", events
    )

###############################################################################
# Database builder
###############################################################################


def create_db(output_path: str):
    # Ensure a *clean* slate each run – delete any pre-existing DB file
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Core schema
    cur.execute(
        """
        CREATE TABLE indices (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE price_types (
            id        INTEGER PRIMARY KEY,
            type_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE index_prices (
            id            INTEGER PRIMARY KEY,
            index_id      INTEGER NOT NULL,
            price_type_id INTEGER NOT NULL,
            price_date    TEXT NOT NULL,
            price         REAL NOT NULL,
            UNIQUE(index_id, price_type_id, price_date),
            FOREIGN KEY(index_id)      REFERENCES indices(id),
            FOREIGN KEY(price_type_id) REFERENCES price_types(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE macro_events (
            id          INTEGER PRIMARY KEY,
            event_date  TEXT NOT NULL,
            description TEXT NOT NULL
        );
        """
    )

    # Seed all tables
    seed_indices(cur)
    seed_price_types(cur)
    seed_prices(cur)
    seed_macro_events(cur)

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (idempotent).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",  # keep same filename expected by tools
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
