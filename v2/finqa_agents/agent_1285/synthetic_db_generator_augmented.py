import argparse
import os
import sqlite3
from datetime import datetime, timedelta
from random import uniform, seed

# ---------------------------------------------------------------------------
# Utility -------------------------------------------------------------------

seed(42)  # deterministic pseudo-random numbers so the DB is reproducible


def daterange(start_date: datetime, end_date: datetime):
    """Yield all days between *start_date* and *end_date* (exclusive of end)."""
    for n in range(int((end_date - start_date).days)):
        yield start_date + timedelta(n)


# ---------------------------------------------------------------------------
# Data definitions -----------------------------------------------------------

# Discovery share-class tickers of interest (these are the *only* ones that
# matter for the answer, but the augmented DB will contain many distractors).
DISCOVERY_SERIES = {
    "A": "disca",
    "B": "discb",
    "C": "disck",  # the one we need
}

# Other securities / indices that serve as noise.
DISTRACTOR_SECURITIES = {
    "DUMMY1": "xyz1",
    "DUMMY2": "xyz2",
    "EU_STOCKS_600": "sx5e",
    "NASDAQ100": "ndx",
}

# Baseline benchmark that the question compares against.
BENCHMARK_TICKER = "s&p 500"

# Full list of cumulative return data that really matter for the answer.
TRUE_CUMULATIVE_RETURNS = {
    "disca": {
        "2008-12-31": 102.53,
        "2009-12-31": 222.09,
        "2010-12-31": 301.96,
        "2011-12-31": 296.67,
        "2012-12-31": 459.67,
    },
    "discb": {
        "2008-12-31": 78.53,
        "2009-12-31": 162.82,
        "2010-12-31": 225.95,
        "2011-12-31": 217.56,
        "2012-12-31": 327.11,
    },
    "disck": {
        "2008-12-31": 83.69,
        "2009-12-31": 165.75,
        "2010-12-31": 229.31,
        "2011-12-31": 235.63,
        "2012-12-31": 365.63,
    },
    "s&p 500": {
        "2008-12-31": 74.86,
        "2009-12-31": 92.42,
        "2010-12-31": 104.24,
        "2011-12-31": 104.23,
        "2012-12-31": 118.21,
    },
}


# ---------------------------------------------------------------------------
# Database creation ----------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # High-level entity table.
    cur.execute(
        """
        CREATE TABLE security (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            category TEXT NOT NULL  -- e.g. discovery, index, peer, distractor
        );
        """
    )

    # One large table for many kinds of metrics -> extra noise columns.
    cur.execute(
        """
        CREATE TABLE return_observation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id INTEGER NOT NULL,
            as_of DATE NOT NULL,
            metric TEXT NOT NULL,        -- e.g. cumulative_total_return, daily_price
            value REAL NOT NULL,
            FOREIGN KEY(security_id) REFERENCES security(id)
        );
        """
    )

    # Extra table that is *not* needed for the answer but will act as noise.
    cur.execute(
        """
        CREATE TABLE corporate_action (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id INTEGER NOT NULL,
            action_date DATE NOT NULL,
            action_type TEXT NOT NULL,
            description TEXT,
            FOREIGN KEY(security_id) REFERENCES security(id)
        );
        """
    )

    conn.commit()


def insert_security(conn: sqlite3.Connection, ticker: str, full_name: str, category: str):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO security (ticker, full_name, category)
        VALUES (?, ?, ?)
        """,
        (ticker, full_name, category),
    )
    conn.commit()
    return cur.lastrowid


def populate_securities(conn: sqlite3.Connection):
    """Insert both real and distractor securities."""
    # Discovery share classes
    for letter, ticker in DISCOVERY_SERIES.items():
        insert_security(conn, ticker, f"Discovery Series {letter}", "discovery")

    # Benchmark
    insert_security(conn, BENCHMARK_TICKER, "S&P 500 Index", "index")

    # Distractors
    for label, ticker in DISTRACTOR_SECURITIES.items():
        insert_security(conn, ticker, label, "distractor")


def populate_true_cumulative_returns(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Fetch ids first
    cur.execute("SELECT id, ticker FROM security;")
    mapping = {ticker: sid for (sid, ticker) in cur.fetchall()}

    rows_to_insert = []
    for ticker, date_values in TRUE_CUMULATIVE_RETURNS.items():
        sid = mapping[ticker]
        for date_str, val in date_values.items():
            rows_to_insert.append(
                (
                    sid,
                    date_str,
                    "cumulative_total_return",
                    val,
                )
            )
    cur.executemany(
        """
        INSERT INTO return_observation (security_id, as_of, metric, value)
        VALUES (?, ?, ?, ?);
        """,
        rows_to_insert,
    )
    conn.commit()


def populate_noise(conn: sqlite3.Connection):
    """Generate lots of irrelevant rows to make the DB harder."""
    cur = conn.cursor()
    cur.execute("SELECT id FROM security WHERE category='distractor';")
    distractor_ids = [row[0] for row in cur.fetchall()]

    # Generate two years of daily closing prices for each distractor security.
    start = datetime(2011, 1, 1)
    end = datetime(2013, 1, 1)
    rows_price = []
    for sid in distractor_ids:
        price = uniform(20.0, 50.0)  # starting price
        for day in daterange(start, end):
            # naive random walk
            price *= 1 + uniform(-0.02, 0.02)
            rows_price.append((sid, day.strftime("%Y-%m-%d"), "daily_closing_price", round(price, 2)))

    cur.executemany(
        """
        INSERT INTO return_observation (security_id, as_of, metric, value)
        VALUES (?, ?, ?, ?);
        """,
        rows_price,
    )

    # Insert fake corporate actions.
    actions = []
    for sid in distractor_ids:
        actions.append((sid, "2012-03-15", "DIVIDEND", "Quarterly dividend"))
        actions.append((sid, "2012-09-15", "SPLIT", "2-for-1 stock split"))
    cur.executemany(
        """
        INSERT INTO corporate_action (security_id, action_date, action_type, description)
        VALUES (?, ?, ?, ?);
        """,
        actions,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point -----------------------------------------------------------

def create_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_securities(conn)
        populate_true_cumulative_returns(conn)
        populate_noise(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB that will be generated.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database generated at {args.output}")


if __name__ == "__main__":
    main()
