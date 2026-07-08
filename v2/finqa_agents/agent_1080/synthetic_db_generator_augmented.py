import argparse
import os
import sqlite3
from datetime import datetime

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This version creates a richer schema that spreads the information needed to
answer the question across several related tables while also populating a large
amount of distracting data.  The relevant impairment-charge information for the
period ending 2018-11-25 is stored in the `impairment_events` table and can be
joined to the `brands` table.  A consolidated, already-summarised total is kept
in the `reported_summaries` table (this mimics management disclosure).

Tables created
--------------
1. brands
   id  |  name (unique)

2. impairment_events
   event_id | brand_id (FK) | event_date | impairment_charge | fair_value | notes
      – Multiple entries per brand across different dates are included as
        distraction.  Only the 2018-11-25 events for three brands are required
        to compute the correct answer (132.1 + 45.1 + 15.4 = 192.6).

3. reported_summaries
   summary_id | period | total_impairment | disclosure_source
      – Contains a single row for the relevant period with the reported total
        (192.6) plus a few irrelevant rows for other periods.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


def generate_database(db_path: str = DB_DEFAULT_PATH):
    # Ensure we always start with a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE brands (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE impairment_events (
            event_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_id           INTEGER NOT NULL,
            event_date         TEXT NOT NULL,                -- ISO-8601 string
            impairment_charge  REAL  NOT NULL,               -- In millions USD
            fair_value         REAL,                         -- Optional, millions
            notes              TEXT,
            FOREIGN KEY (brand_id) REFERENCES brands(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE reported_summaries (
            summary_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            period             TEXT NOT NULL,     -- e.g., 'Q2-2019'
            total_impairment   REAL NOT NULL,     -- In millions USD
            disclosure_source  TEXT               -- free text / URL
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data
    # ------------------------------------------------------------------
    # 1. Brands – include both relevant and irrelevant ones.
    brand_names = [
        "progresso",
        "food should taste good",
        "mountain high",
        "annies",                # noise brand
        "cheerios",              # noise brand
    ]
    cur.executemany("INSERT INTO brands(name) VALUES (?);", [(b,) for b in brand_names])

    # Helper: map brand name -> id for FK inserts
    cur.execute("SELECT id, name FROM brands;")
    brand_id_map = {name: bid for bid, name in cur.fetchall()}

    # 2. Impairment events
    impairment_rows = [
        # Relevant events (2018-11-25)
        (brand_id_map["progresso"], "2018-11-25", 132.1, 330.0, "Fiscal 2019 Q2 impairment"),
        (brand_id_map["food should taste good"], "2018-11-25", 45.1, None, "Fiscal 2019 Q2 impairment"),
        (brand_id_map["mountain high"], "2018-11-25", 15.4, None, "Fiscal 2019 Q2 impairment"),

        # Distraction: earlier impairments or other brands
        (brand_id_map["progresso"], "2017-05-28", 5.0, 350.0, "Prior year small adjustment"),
        (brand_id_map["annies"], "2018-11-25", 3.2, 120.0, "Noise – unrelated to question"),
        (brand_id_map["cheerios"], "2019-02-24", 0.0, 500.0, "No impairment but fair value disclosure"),
    ]
    cur.executemany(
        """
        INSERT INTO impairment_events(brand_id, event_date, impairment_charge, fair_value, notes)
        VALUES (?, ?, ?, ?, ?);
        """,
        impairment_rows,
    )

    # 3. Reported summaries – include relevant period and noise periods
    summary_rows = [
        ("Q2-2019", 192.6, "10-Q filing"),  # relevant total
        ("Q4-2018", 8.2, "Annual report FY2018"),  # noise summary
        ("Q1-2020", 0.0, "10-Q filing"),  # another noise summary
    ]
    cur.executemany(
        "INSERT INTO reported_summaries(period, total_impairment, disclosure_source) VALUES (?, ?, ?);",
        summary_rows,
    )

    # Commit and close
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer schema.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    generate_database(args.output)
