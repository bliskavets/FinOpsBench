import argparse
import os
import sqlite3
import random
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator significantly increases
complexity versus the minimal DB produced in step-2.  It introduces multiple
normalized tables, extra (irrelevant) securities, several redemption events,
and a key-value metrics table so that the atomic facts (shares, price) that
lead to the final answer are now **split across rows**.

Schema Overview
===============
1. securities
   id              INTEGER  PK
   name            TEXT     UNIQUE NOT NULL
   category        TEXT
   ticker          TEXT

2. redemption_events
   id              INTEGER  PK
   security_id     INTEGER  FK → securities(id)
   action_date     TEXT     ISO-8601 date
   description     TEXT
   currency        TEXT     (e.g. "USD")

3. redemption_metrics  (key-value pairs for each event)
   id              INTEGER  PK
   redemption_id   INTEGER  FK → redemption_events(id)
   metric_name     TEXT
   metric_value    INTEGER  (stored as plain integer for ease of math)

Only the *Series M Preferred Stock* event on **2012-12-10** contains the
critical metrics `shares = 5001` and `price_per_share = 100000`.  Several
additional noise events/metrics are inserted so that an agent must reason
correctly instead of grabbing the first row it sees.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_connection(path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS securities (
            id       INTEGER PRIMARY KEY,
            name     TEXT UNIQUE NOT NULL,
            category TEXT,
            ticker   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redemption_events (
            id          INTEGER PRIMARY KEY,
            security_id INTEGER NOT NULL,
            action_date TEXT NOT NULL,
            description TEXT,
            currency    TEXT DEFAULT 'USD',
            FOREIGN KEY (security_id) REFERENCES securities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redemption_metrics (
            id             INTEGER PRIMARY KEY,
            redemption_id  INTEGER NOT NULL,
            metric_name    TEXT NOT NULL,
            metric_value   INTEGER NOT NULL,
            FOREIGN KEY (redemption_id) REFERENCES redemption_events(id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def add_security(cur, name: str, category: str, ticker: str) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO securities (name, category, ticker) VALUES (?, ?, ?);",
        (name, category, ticker),
    )
    cur.execute("SELECT id FROM securities WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def add_redemption_event(cur, security_id: int, action_date: str, description: str) -> int:
    cur.execute(
        """
        INSERT INTO redemption_events (security_id, action_date, description)
        VALUES (?, ?, ?);
        """,
        (security_id, action_date, description),
    )
    return cur.lastrowid


def add_metric(cur, redemption_id: int, name: str, value: int):
    cur.execute(
        "INSERT INTO redemption_metrics (redemption_id, metric_name, metric_value) VALUES (?, ?, ?);",
        (redemption_id, name, value),
    )


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Real target security
    series_m_id = add_security(cur, "Series M Preferred Stock", "Preferred Stock", "PNC-PRM")

    # Noise securities
    series_n_id = add_security(cur, "Series N Preferred Stock", "Preferred Stock", "PNC-PRN")
    common_id   = add_security(cur, "Common Stock", "Common", "PNC")

    # --- 1) True redemption event (Series M, 2012-12-10) ---
    true_event_id = add_redemption_event(
        cur,
        series_m_id,
        "2012-12-10",
        "Full redemption of Series M preferred stock",
    )
    add_metric(cur, true_event_id, "shares", 5001)
    add_metric(cur, true_event_id, "price_per_share", 100000)
    # Extra irrelevant metric
    add_metric(cur, true_event_id, "transaction_fee", 0)

    # --- 2) Additional redemption event for Series M (noise) ---
    noise_event_id = add_redemption_event(
        cur,
        series_m_id,
        "2014-06-30",
        "Partial buyback of Series M preferred stock",
    )
    add_metric(cur, noise_event_id, "shares", 100)
    add_metric(cur, noise_event_id, "price_per_share", 120000)

    # --- 3) Redemption event for another security (Series N) ---
    other_event_id = add_redemption_event(
        cur,
        series_n_id,
        "2013-03-15",
        "Quarterly redemption of Series N",
    )
    add_metric(cur, other_event_id, "shares", 3000)
    add_metric(cur, other_event_id, "price_per_share", 95000)

    # --- 4) Corporate action unrelated to redemptions (Common Stock buyback) ---
    buyback_event_id = add_redemption_event(
        cur,
        common_id,
        "2012-10-25",
        "Open-market share repurchase (common)",
    )
    add_metric(cur, buyback_event_id, "shares", 250000)
    add_metric(cur, buyback_event_id, "avg_price", 5600)  # price in cents to mislead

    conn.commit()


# ---------------------------------------------------------------------------
# Synthetic noise data generation helpers (optional)
# ---------------------------------------------------------------------------

def generate_random_noise(conn: sqlite3.Connection, num_extra_events: int = 15):
    """Insert extra redemption events with random data to make the DB larger."""
    cur = conn.cursor()

    # Fetch existing security IDs; we will reuse them randomly
    cur.execute("SELECT id FROM securities;")
    security_ids = [row[0] for row in cur.fetchall()]
    if not security_ids:
        return

    for _ in range(num_extra_events):
        security_id = random.choice(security_ids)
        # Random date within the last 15 years
        start_date = datetime(2008, 1, 1)
        random_days = random.randint(0, 15 * 365)
        date_str = (start_date + timedelta(days=random_days)).strftime("%Y-%m-%d")

        event_id = add_redemption_event(
            cur,
            security_id,
            date_str,
            "Synthetic noise redemption event",
        )
        add_metric(cur, event_id, "shares", random.randint(50, 10000))
        add_metric(cur, event_id, "price_per_share", random.randint(1000, 200000))
    conn.commit()


# ---------------------------------------------------------------------------
# main()
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for the PNC redemption task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten (default: synthetic_finance.db)",
    )
    parser.add_argument("--with_noise", action="store_true", help="Add a batch of additional random events for extra confusion.")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_core_data(conn)
        if args.with_noise:
            generate_random_noise(conn, num_extra_events=25)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
