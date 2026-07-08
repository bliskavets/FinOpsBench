import argparse
import os
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py

Creates a richer SQLite database than the minimal version.  The schema is
split so that information the agent ultimately needs (expected dividends and
per-share dividend) is stored in multiple related tables, with distracting
additional data mixed in.

Schema
------
1. dividend_announcements
     id INTEGER PK
     announcement_date TEXT  -- ISO yyyy-mm-dd
     dividend_per_share REAL -- USD
     frequency TEXT          -- 'quarterly', 'annual', etc.

2. dividend_forecast_periods
     id INTEGER PK
     period_description TEXT         -- e.g. 'next twelve months'
     based_on_announcement_id INTEGER REFERENCES dividend_announcements(id)

3. dividend_forecast_values
     id INTEGER PK
     forecast_id INTEGER REFERENCES dividend_forecast_periods(id)
     metric TEXT                    -- e.g. 'total_dividends'
     value_mm REAL                  -- value in millions USD

4. share_repurchase_authorizations (completely irrelevant for the task)
     id INTEGER PK
     authorization_date TEXT
     remaining_authorization_mm REAL

All monetary amounts ending with _mm are in millions of USD.
"""

def create_database(db_path: str):
    # Delete existing db to make script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys
    cur.execute("PRAGMA foreign_keys = ON;")

    ######################################
    # Create tables
    ######################################

    cur.execute(
        """
        CREATE TABLE dividend_announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            announcement_date TEXT NOT NULL,
            dividend_per_share REAL NOT NULL,
            frequency TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_forecast_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_description TEXT NOT NULL,
            based_on_announcement_id INTEGER NOT NULL,
            FOREIGN KEY(based_on_announcement_id) REFERENCES dividend_announcements(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_forecast_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            forecast_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value_mm REAL NOT NULL,
            FOREIGN KEY(forecast_id) REFERENCES dividend_forecast_periods(id)
        );
        """
    )

    # Extra irrelevant table to add noise
    cur.execute(
        """
        CREATE TABLE share_repurchase_authorizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            authorization_date TEXT NOT NULL,
            remaining_authorization_mm REAL NOT NULL
        );
        """
    )

    ######################################
    # Populate tables
    ######################################

    # Insert several dividend announcements (older ones + the relevant one)
    announcements = [
        ("2017-02-15", 0.18, "quarterly"),
        ("2017-05-15", 0.18, "quarterly"),
        ("2017-08-15", 0.18, "quarterly"),
        ("2017-11-15", 0.18, "quarterly"),
        # The one the calculation should ultimately rely on
        ("2018-02-14", 0.21, "quarterly"),
    ]

    announcement_ids = []
    for ann_date, per_share, freq in announcements:
        cur.execute(
            """INSERT INTO dividend_announcements (announcement_date, dividend_per_share, frequency)
                   VALUES (?, ?, ?);""",
            (ann_date, per_share, freq),
        )
        announcement_ids.append(cur.lastrowid)

    # Create forecast periods tied to the *relevant* announcement (id of 2018-02-14)
    relevant_announcement_id = announcement_ids[-1]

    forecast_periods = [
        ("next twelve months", relevant_announcement_id),
        ("fiscal 2018", relevant_announcement_id),
        ("next twenty four months", relevant_announcement_id),
    ]

    forecast_ids = []
    for period_desc, ann_id in forecast_periods:
        cur.execute(
            """INSERT INTO dividend_forecast_periods (period_description, based_on_announcement_id)
                   VALUES (?, ?);""",
            (period_desc, ann_id),
        )
        forecast_ids.append(cur.lastrowid)

    # Insert values for each forecast (only one exact figure is needed for the task)
    forecast_values = [
        # Forecast id 1 -> "next twelve months" (the key figure)
        (forecast_ids[0], "total_dividends", 320.0),
        # Extra figures which act as distractors
        (forecast_ids[1], "total_dividends", 320.0),  # identical value but different label
        (forecast_ids[2], "total_dividends", 650.0),
    ]

    for f_id, metric, value in forecast_values:
        cur.execute(
            """INSERT INTO dividend_forecast_values (forecast_id, metric, value_mm)
                   VALUES (?, ?, ?);""",
            (f_id, metric, value),
        )

    # Populate share repurchase authorizations (irrelevant data)
    repurchase_rows = [
        ("2017-12-20", 1500.0),
        ("2018-07-10", 1200.0),
    ]
    for auth_date, remaining in repurchase_rows:
        cur.execute(
            """INSERT INTO share_repurchase_authorizations (authorization_date, remaining_authorization_mm)
                   VALUES (?, ?);""",
            (auth_date, remaining),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
