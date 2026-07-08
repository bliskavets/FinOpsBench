import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

# -----------------------------
#  Synthetic DB (Augmented)
# -----------------------------
# In the *simple* environment we stored the two relevant numbers inside
# a single table.  To increase the reasoning difficulty for the agent we
# now normalise the schema and add distracting but realistic looking data.
#
#   1. `locations`      – Domestic vs. Foreign subsidiaries (and a few extra)
#   2. `cash_categories`– Different kinds of liquid assets
#   3. `cash_holdings`  – Fact table with a (year, location, category) key
#   4. `exchange_rates` – Irrelevant for the task, but plausible noise
#   5. `holidays`       – Another completely irrelevant table
#
# The *real* answer (foreign-held cash / cash equivalents & marketable
# securities for FY-2012 and FY-2011) is contained in rows where
#   location   = "Foreign Subsidiaries" (code 1)
#   category   = "Cash, Cash Equivalents & Marketable Securities" (code 1)
#   fiscal_year ∈ {2011, 2012}
#
# All other rows / tables are decoys, added solely to force the agent to
# pick the correct join path and to avoid one-hop solutions.
# ----------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create the augmented schema."""
    cur.executescript(
        """
        CREATE TABLE locations (
            location_id   INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE cash_categories (
            category_id   INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE cash_holdings (
            fiscal_year   INTEGER NOT NULL,
            report_date   TEXT   NOT NULL,
            location_id   INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            amount_billion REAL  NOT NULL,
            PRIMARY KEY (fiscal_year, location_id, category_id),
            FOREIGN KEY(location_id)  REFERENCES locations(location_id),
            FOREIGN KEY(category_id) REFERENCES cash_categories(category_id)
        );

        -- Completely irrelevant but realistic extra tables
        CREATE TABLE exchange_rates (
            date TEXT PRIMARY KEY,
            usd_to_eur REAL NOT NULL,
            usd_to_gbp REAL NOT NULL
        );

        CREATE TABLE holidays (
            country TEXT NOT NULL,
            holiday_date TEXT NOT NULL,
            name TEXT NOT NULL,
            PRIMARY KEY(country, holiday_date)
        );
        """
    )


def populate_reference_tables(cur: sqlite3.Cursor) -> None:
    """Insert rows into `locations` and `cash_categories`."""
    locations = [
        (1, "Foreign Subsidiaries"),
        (2, "Domestic Holdings"),
        (3, "Treasury Department"),  # decoy
    ]

    categories = [
        (1, "Cash, Cash Equivalents & Marketable Securities"),
        (2, "Accounts Receivable, Net"),              # decoy
        (3, "Inventories"),                           # decoy
        (4, "Short-Term Investments"),                # decoy
    ]

    cur.executemany("INSERT INTO locations VALUES (?, ?);", locations)
    cur.executemany("INSERT INTO cash_categories VALUES (?, ?);", categories)


def populate_cash_holdings(cur: sqlite3.Cursor) -> None:
    """Insert fact rows.  We put the *critical* data first and then fill
    in lots of noisy rows for other (year, location, category) combos."""
    # Critical rows (truth for the task)
    critical_rows = [
        # fiscal_year, report_date, location_id, category_id, amount_billion
        (2012, "2012-09-29", 1, 1, 82.6),  # foreign cash 2012
        (2011, "2011-09-24", 1, 1, 54.3),  # foreign cash 2011
    ]

    cur.executemany(
        "INSERT INTO cash_holdings VALUES (?, ?, ?, ?, ?);", critical_rows
    )

    # Generate decoy rows for years 2008-2014, multiple locations/categories
    years = list(range(2008, 2015))
    locations = [1, 2, 3]
    categories = [1, 2, 3, 4]

    random.seed(42)

    for yr in years:
        # skip the already inserted critical combo
        for loc in locations:
            for cat in categories:
                if (yr, loc, cat) in [(2012, 1, 1), (2011, 1, 1)]:
                    continue
                # Random report date around end of September
                report_date = (
                    datetime(yr, 9, 20) + timedelta(days=random.randint(0, 15))
                ).strftime("%Y-%m-%d")

                # Random but plausible amount ranges (billions)
                base = random.uniform(10, 120)
                amount = round(base, 1)
                cur.execute(
                    "INSERT INTO cash_holdings VALUES (?, ?, ?, ?, ?);",
                    (yr, report_date, loc, cat, amount),
                )


def populate_exchange_rates(cur: sqlite3.Cursor) -> None:
    """Fill the exchange_rates table with random noise – entirely irrelevant."""
    start = datetime(2010, 1, 1)
    for i in range(0, 365 * 3, 7):  # weekly data for three years
        day = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        usd_eur = round(random.uniform(0.7, 0.95), 4)
        usd_gbp = round(random.uniform(0.55, 0.75), 4)
        cur.execute(
            "INSERT INTO exchange_rates VALUES (?, ?, ?);", (day, usd_eur, usd_gbp)
        )


def populate_holidays(cur: sqlite3.Cursor) -> None:
    holidays = [
        ("US", "2012-12-25", "Christmas Day"),
        ("US", "2012-01-01", "New Year's Day"),
        ("UK", "2012-12-25", "Christmas Day"),
        ("FR", "2012-07-14", "Bastille Day"),
    ]
    cur.executemany("INSERT INTO holidays VALUES (?, ?, ?);", holidays)


def create_database(db_path: str) -> None:
    # Remove existing DB for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_reference_tables(cur)
    populate_cash_holdings(cur)
    populate_exchange_rates(cur)
    populate_holidays(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()
    create_database(args.output)
