import argparse
import sqlite3
from datetime import date, timedelta
import random


def _last_day_of_month(year: int, month: int) -> date:
    """Return date object for the last day of the given month."""
    if month == 12:
        return date(year, 12, 31)
    first_next_month = date(year, month + 1, 1)
    return first_next_month - timedelta(days=1)


def _generate_monthly_balances(cur):
    """Populate share_balances table with month-end records for 2008-2010 inclusive.
    Along the way we make the path to the answer noisier by inserting additional years
    (2007 and 2011) and by introducing small random fluctuations inside every year.
    The key factual anchors that MUST stay intact are:
        2008-12-31  →  1194  (beginning balance for 2009)
        2009-12-31  →  1195  (ending balance for 2009)
    All other values are synthetic and irrelevant to the final answer.
    """
    # Hard-coded anchors we need for the task
    anchors = {
        date(2008, 12, 31): 1194.0,
        date(2009, 12, 31): 1195.0,
        date(2010, 12, 31): 1361.0,
    }

    # Helper to upsert one row
    def upsert(d: date, shares: float):
        cur.execute(
            """
            INSERT OR REPLACE INTO share_balances(date, shares_outstanding)
            VALUES(?, ?);
            """,
            (d.isoformat(), shares),
        )

    # First, insert anchors so they never get overwritten by the synthetic generator
    for d, s in anchors.items():
        upsert(d, s)

    random.seed(42)
    
    # Generate synthetic month-end data 2007-01-31 through 2011-12-31
    synthetic_years = range(2007, 2012)
    running_value = 1180.0  # start a bit lower than first anchor

    for y in synthetic_years:
        for m in range(1, 13):
            month_end = _last_day_of_month(y, m)
            # Skip if this is an anchor we already inserted
            if month_end in anchors:
                running_value = anchors[month_end]  # realign running value
                continue

            # Create a small random walk within ±2 shares except that we will roughly
            # trend upwards over time so that long-term numbers make sense.
            drift = 0.3  # steady upward drift per month
            noise = random.uniform(-2.0, 2.0)
            running_value = max(1000.0, running_value + drift + noise)
            upsert(month_end, round(running_value, 1))


def _generate_yearly_stats(cur):
    """Create a helper table that stores beginning and ending balances for each year.
    Values for 2008-2010 are aligned with the anchors used above so the answer is
    reachable via more than one hop if the agent chooses this table instead of the
    low-level month-end table.
    """
    years_info = [
        (2008, 1180.0, 1194.0),  # synthetic beginning, anchored ending
        (2009, 1194.0, 1195.0),  # critical row for the question
        (2010, 1195.0, 1361.0),  # synthetic beginning aligned with 2009 ending
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO yearly_share_stats(year, beginning_balance, ending_balance)
        VALUES(?, ?, ?);
        """,
        years_info,
    )


def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Main table with granular month-end balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_balances(
            date TEXT PRIMARY KEY,
            shares_outstanding REAL NOT NULL
        );
        """
    )

    # Helper table with yearly beginning / ending numbers (adds alternative route)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_share_stats(
            year INTEGER PRIMARY KEY,
            beginning_balance REAL NOT NULL,
            ending_balance   REAL NOT NULL
        );
        """
    )

    # Extra noisy table not needed for the task
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS trading_days(
            date TEXT PRIMARY KEY,
            open_price REAL,
            close_price REAL
        );
        """
    )

    # Populate data
    _generate_monthly_balances(cur)
    _generate_yearly_stats(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database should be created",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
