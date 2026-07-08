import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic-finance database generator
----------------------------------------------
This script builds a richer SQLite database that models employee share-purchase
activity in a more granular fashion than the original version.  In particular
it splits the annual share-purchase totals into the two purchase periods that
exist in the scenario narrative (Oct–Mar and Apr–Sep).  Additional distracting
information is introduced in separate tables so that an agent needs to identify
and use only the relevant relations.

The correct answer to the target question (56 % growth from 2008→2009) can be
obtained by summing the two purchase-period rows that belong to each year and
then computing the percentage change between the 2008 and 2009 totals.
"""

# ---------------------------------------------------------------------------
# Helper – deterministic pseudo-random generator so that the DB is reproducible
# ---------------------------------------------------------------------------
RND = random.Random(42)

# ---------------------------------------------------------------------------
# Core deterministic data derived from the scenario (in millions of shares)
# ---------------------------------------------------------------------------
PERIODIC_PURCHASE_DATA = [
    # year, period_id, period_label, shares_million
    # 2007
    (2007, 1, "Oct 2006–Mar 2007", 5.1),
    (2007, 2, "Apr 2007–Sep 2007", 5.1),
    # 2008
    (2008, 1, "Oct 2007–Mar 2008", 9.4),
    (2008, 2, "Apr 2008–Sep 2008", 9.5),
    # 2009 – target year in the question
    (2009, 1, "Oct 2008–Mar 2009", 14.2),
    (2009, 2, "Apr 2009–Sep 2009", 15.2),
]

# ---------------------------------------------------------------------------
# Additional noise / distractor tables --------------------------------------
# ---------------------------------------------------------------------------

def _generate_dummy_prices(cur):
    """Create an irrelevant table with daily share prices (distractor)."""
    cur.execute(
        """
        CREATE TABLE daily_market_prices (
            trade_date TEXT PRIMARY KEY,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER
        )
        """
    )

    # Populate with 50 synthetic rows
    base_price = 10.0
    for day in range(1, 51):
        price_variation = RND.uniform(-0.5, 0.5)
        open_price = base_price + price_variation
        close_price = open_price + RND.uniform(-0.3, 0.3)
        high_price = max(open_price, close_price) + RND.uniform(0, 0.4)
        low_price = min(open_price, close_price) - RND.uniform(0, 0.4)
        volume = RND.randint(1_000_000, 5_000_000)

        cur.execute(
            "INSERT INTO daily_market_prices VALUES (?, ?, ?, ?, ?, ?)",
            (f"2020-01-{day:02d}", open_price, high_price, low_price, close_price, volume),
        )


def _generate_participant_metadata(cur):
    """Another distracting table with anonymous participant metadata."""
    cur.execute(
        """
        CREATE TABLE espp_participants (
            employee_id INTEGER PRIMARY KEY,
            hire_year INTEGER,
            country TEXT,
            active INTEGER -- boolean 0/1
        )
        """
    )

    for emp_id in range(1, 301):
        hire_year = RND.choice(range(1995, 2020))
        country = RND.choice(["US", "DE", "IN", "CN", "BR", "UK"])
        active = RND.choice([0, 1])
        cur.execute(
            "INSERT INTO espp_participants VALUES (?, ?, ?, ?)",
            (emp_id, hire_year, country, active),
        )

# ---------------------------------------------------------------------------
# Main DB creation logic -----------------------------------------------------
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path):
    """Create an SQLite DB with granular ESPP purchase data and distractions."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure idempotency: drop existing schema if present
    cur.executescript(
        """
        DROP TABLE IF EXISTS purchase_periods;
        DROP TABLE IF EXISTS daily_market_prices;
        DROP TABLE IF EXISTS espp_participants;
        """
    )

    # Main table that will be required to answer the question
    cur.execute(
        """
        CREATE TABLE purchase_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            period_id INTEGER NOT NULL, -- 1 or 2
            period_label TEXT,
            shares_million REAL NOT NULL,
            UNIQUE(year, period_id)
        )
        """
    )

    cur.executemany(
        "INSERT INTO purchase_periods (year, period_id, period_label, shares_million) VALUES (?, ?, ?, ?)",
        PERIODIC_PURCHASE_DATA,
    )

    # Distractor tables ------------------------------------------------------
    _generate_dummy_prices(cur)
    _generate_participant_metadata(cur)

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Entry-point ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
