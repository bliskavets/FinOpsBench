import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ------------------------------
# Helper functions for seeding
# ------------------------------

def seed_companies(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert company rows and return list of (id, ticker)"""
    companies = [
        ("HUM", "Humana Inc."),
        ("AET", "Aetna Inc."),
        ("CVS", "CVS Health Corporation"),
        ("UNH", "UnitedHealth Group"),
        ("SP500", "S&P 500 Index"),
        ("PEER", "Dow Jones U.S. Select Health Care Providers Index"),
    ]
    res: List[Tuple[int, str]] = []
    for ticker, name in companies:
        cur.execute(
            "INSERT INTO companies (ticker, name) VALUES (?, ?)",
            (ticker, name),
        )
        res.append((cur.lastrowid, ticker))
    return res


def seed_report_dates(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    dates = [
        "12/31/2010",
        "12/31/2011",
        "12/31/2012",
        "12/31/2013",
        "12/31/2014",
        "12/31/2015",
    ]
    res: List[Tuple[int, str]] = []
    for d in dates:
        cur.execute("INSERT INTO report_dates (date) VALUES (?)", (d,))
        res.append((cur.lastrowid, d))
    return res


def seed_metrics(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    metrics = [
        "TOTAL_RETURN",  # what the question is about
        "PRICE",  # noisy / distractor
        "MARKET_CAP",  # noisy / distractor
    ]
    res: List[Tuple[int, str]] = []
    for m in metrics:
        cur.execute("INSERT INTO metrics (name) VALUES (?)", (m,))
        res.append((cur.lastrowid, m))
    return res


def seed_performance(cur: sqlite3.Cursor,
                      company_map: dict,
                      date_map: dict,
                      metric_map: dict):
    """Seed performance rows with both ground-truth and noisy values."""
    # Ground-truth TOTAL_RETURN values for HUM (ticker) – same as the scenario
    hum_values = {
        "12/31/2010": 100,
        "12/31/2011": 162,
        "12/31/2012": 128,
        "12/31/2013": 195,
        "12/31/2014": 274,
        "12/31/2015": 343,
    }

    # TOTAL_RETURN for indices (optional, not required for answer)
    sp500_values = {
        "12/31/2010": 100,
        "12/31/2011": 102,
        "12/31/2012": 118,
        "12/31/2013": 157,
        "12/31/2014": 178,
        "12/31/2015": 181,
    }
    peer_values = {
        "12/31/2010": 100,
        "12/31/2011": 110,
        "12/31/2012": 129,
        "12/31/2013": 177,
        "12/31/2014": 226,
        "12/31/2015": 239,
    }

    def insert_series(ticker: str, series: dict):
        for d, v in series.items():
            cur.execute(
                """
                INSERT INTO performance (company_id, date_id, metric_id, value)
                VALUES (?, ?, ?, ?)
                """,
                (
                    company_map[ticker],
                    date_map[d],
                    metric_map["TOTAL_RETURN"],
                    v,
                ),
            )

    insert_series("HUM", hum_values)
    insert_series("SP500", sp500_values)
    insert_series("PEER", peer_values)

    # Add noisy data for other companies/metrics/dates
    random.seed(42)
    distractor_tickers = ["AET", "CVS", "UNH"]
    for ticker in distractor_tickers:
        for d in date_map.keys():
            # Random TOTAL_RETURN roughly 80-300
            value = random.randint(80, 300)
            cur.execute(
                "INSERT INTO performance (company_id, date_id, metric_id, value) VALUES (?,?,?,?)",
                (company_map[ticker], date_map[d], metric_map["TOTAL_RETURN"], value),
            )

    # Seed PRICE & MARKET_CAP metrics with random numbers to act as distractors
    all_tickers = list(company_map.keys())
    for metric in ("PRICE", "MARKET_CAP"):
        for ticker in all_tickers:
            for d in date_map.keys():
                fake_val = random.uniform(10, 500) if metric == "PRICE" else random.uniform(1e3, 1e5)
                cur.execute(
                    "INSERT INTO performance (company_id, date_id, metric_id, value) VALUES (?,?,?,?)",
                    (company_map[ticker], date_map[d], metric_map[metric], fake_val),
                )


# ------------------------------
# Main DB creation routine
# ------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT UNIQUE NOT NULL,
            name   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS report_dates (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS performance (
            company_id INTEGER NOT NULL,
            date_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value      REAL    NOT NULL,
            PRIMARY KEY (company_id, date_id, metric_id),
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (date_id)    REFERENCES report_dates(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )
    conn.commit()


def seed_all(conn: sqlite3.Connection):
    cur = conn.cursor()

    company_rows = seed_companies(cur)
    date_rows = seed_report_dates(cur)
    metric_rows = seed_metrics(cur)

    # Build quick lookup maps: ticker -> id, date -> id, metric name -> id
    company_map = {ticker: cid for cid, ticker in company_rows}
    date_map = {date: did for did, date in date_rows}
    metric_map = {name: mid for mid, name in metric_rows}

    seed_performance(cur, company_map, date_map, metric_map)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_all(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
