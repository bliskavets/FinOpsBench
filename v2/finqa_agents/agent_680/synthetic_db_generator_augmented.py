import argparse
import random
import sqlite3
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite schema that still encodes the key facts needed to
answer the question but surrounds them with additional, potentially
distracting, information so that the reasoning path becomes longer and less
trivial.

Schema overview (PK columns are marked with *):

    segments
        *segment_id INTEGER
        name TEXT UNIQUE NOT NULL

    end_markets
        *market_id INTEGER
        name TEXT UNIQUE NOT NULL

    metrics
        *metric_id INTEGER
        name TEXT UNIQUE NOT NULL   -- e.g. "third_party_sales" / "EBITDA"

    sales_facts
        *segment_id INTEGER  -> segments.segment_id
        *year INTEGER
        *metric_id INTEGER   -> metrics.metric_id
        amount REAL NOT NULL

    market_share_facts
        *segment_id INTEGER
        *market_id INTEGER
        *year INTEGER
        share_percentage REAL NOT NULL

    acquisitions            -- purely decorative, not required for the answer
        *acq_id INTEGER
        segment_id INTEGER
        target_company TEXT
        announcement DATE
        close DATE
        purchase_price REAL
        expected_sales_2019 REAL

Only one specific combination of rows is actually needed later:
    • EPS 2015  third-party sales   == 5,342
    • EPS->Aerospace share 2015     == 70 %
The rest of the data is random noise to make the DB less exploitable.
"""

def build_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS end_markets (
            market_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sales_facts (
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (segment_id, year, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id) ON DELETE CASCADE,
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)  ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS market_share_facts (
            segment_id INTEGER NOT NULL,
            market_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            share_percentage REAL NOT NULL,
            PRIMARY KEY (segment_id, market_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id) ON DELETE CASCADE,
            FOREIGN KEY (market_id) REFERENCES end_markets(market_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS acquisitions (
            acq_id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            target_company TEXT NOT NULL,
            announcement DATE,
            close DATE,
            purchase_price REAL,
            expected_sales_2019 REAL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id) ON DELETE CASCADE
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate lookup tables (segments, markets, metrics)
    # ------------------------------------------------------------------
    segments = [
        "engineered products and solutions",    # EPS – the one we need
        "global rolled products",
        "alumina",
        "aluminum",
    ]
    markets = [
        "aerospace",
        "commercial transportation",
        "power generation",
        "oil and gas",
        "automotive",
    ]
    metrics = [
        "third_party_sales",
        "internal_sales",
        "EBITDA",
    ]

    cur.executemany("INSERT OR IGNORE INTO segments(name) VALUES (?)", [(s,) for s in segments])
    cur.executemany("INSERT OR IGNORE INTO end_markets(name) VALUES (?)", [(m,) for m in markets])
    cur.executemany("INSERT OR IGNORE INTO metrics(name) VALUES (?)", [(m,) for m in metrics])

    # Helper maps from name -> id for foreign-key inserts
    cur.execute("SELECT segment_id, name FROM segments")
    segment_id_of = {name: sid for sid, name in cur.fetchall()}
    cur.execute("SELECT market_id, name FROM end_markets")
    market_id_of = {name: mid for mid, name in cur.fetchall()}
    cur.execute("SELECT metric_id, name FROM metrics")
    metric_id_of = {name: mid for mid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the *essential* facts that lead to the answer
    # ------------------------------------------------------------------
    eps_id = segment_id_of["engineered products and solutions"]
    third_party_metric_id = metric_id_of["third_party_sales"]
    aerospace_market_id = market_id_of["aerospace"]

    cur.execute(
        """
        INSERT OR REPLACE INTO sales_facts
            (segment_id, year, metric_id, amount)
        VALUES (?, ?, ?, ?)
        """,
        (eps_id, 2015, third_party_metric_id, 5342.0),
    )

    cur.execute(
        """
        INSERT OR REPLACE INTO market_share_facts
            (segment_id, market_id, year, share_percentage)
        VALUES (?, ?, ?, ?)
        """,
        (eps_id, aerospace_market_id, 2015, 70.0),
    )

    # ------------------------------------------------------------------
    # Add plenty of *irrelevant* rows to make the DB noisy
    # ------------------------------------------------------------------
    random.seed(42)

    # Random sales for other segments / years / metrics
    for seg_name in segments:
        seg_id = segment_id_of[seg_name]
        for yr in range(2013, 2021):
            for met_name in metrics:
                met_id = metric_id_of[met_name]
                # Avoid overwriting the critical EPS 2015 third-party row
                if seg_id == eps_id and yr == 2015 and met_id == third_party_metric_id:
                    continue
                amount = round(random.uniform(100, 8000), 1)
                cur.execute(
                    "INSERT OR REPLACE INTO sales_facts (segment_id, year, metric_id, amount) values (?,?,?,?)",
                    (seg_id, yr, met_id, amount),
                )

    # Random market share data (which may not add up to 100 % intentionally)
    for seg_name in segments:
        seg_id = segment_id_of[seg_name]
        for yr in range(2013, 2021):
            for mkt_name in markets:
                mkt_id = market_id_of[mkt_name]
                # Skip the canonical EPS-Aerospace 2015 70 % row
                if seg_id == eps_id and mkt_id == aerospace_market_id and yr == 2015:
                    continue
                share = round(random.uniform(1, 60), 1)
                cur.execute(
                    "INSERT OR REPLACE INTO market_share_facts (segment_id, market_id, year, share_percentage) values (?,?,?,?)",
                    (seg_id, mkt_id, yr, share),
                )

    # Decorative acquisition information for EPS (noise)
    acquisitions = [
        (eps_id, "Tital", date(2015, 3, 9), date(2015, 3, 30), 110.0, 130.0),
        (eps_id, "RTI International Metals", date(2015, 3, 9), date(2015, 7, 23), 1000.0, 1200.0),
        (eps_id, "Firth Rixson", date(2014, 6, 26), date(2014, 11, 19), 2850.0, 970.0),
    ]
    cur.executemany(
        """
        INSERT INTO acquisitions (segment_id, target_company, announcement, close, purchase_price, expected_sales_2019)
        VALUES (?,?,?,?,?,?)
        """,
        acquisitions,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic_finance.db with extra noise")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database file")
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
