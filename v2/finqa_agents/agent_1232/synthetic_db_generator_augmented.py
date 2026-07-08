import argparse
import os
import sqlite3
from typing import List, Tuple

"""synthetic_db_generator_augmented.py

Creates a more elaborate SQLite database that ultimately still allows the
ratio between 2010 and 2009 pre-tax catastrophe losses to be derived, but
only after aggregating data that is now spread across multiple related
tables (events, reinsurance recoveries, corporate cessions, yearly
summary, etc.).  Additional decoy rows are also inserted to increase the
search space and make the environment harder for an agent to navigate.
"""

def _make_schema(cur: sqlite3.Cursor):
    """Create the relational schema for the augmented finance database."""
    # Base table – every catastrophe event that produced a gross loss
    cur.execute(
        """
        CREATE TABLE catastrophe_events (
            event_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            event_name   TEXT NOT NULL,
            event_date   TEXT NOT NULL,              -- ISO YYYY-MM-DD
            calendar_year INTEGER NOT NULL,
            gross_loss   REAL  NOT NULL              -- in millions USD, before any reinsurance or cessions
        );
        """
    )

    # Table capturing the amount recovered through event-specific reinsurance
    cur.execute(
        """
        CREATE TABLE reinsurance_recoveries (
            event_id         INTEGER PRIMARY KEY,
            recovery_amount  REAL NOT NULL,          -- millions USD
            FOREIGN KEY(event_id) REFERENCES catastrophe_events(event_id)
        );
        """
    )

    # Table capturing additional corporate-level cessions applied to the event
    cur.execute(
        """
        CREATE TABLE corporate_cessions (
            event_id        INTEGER PRIMARY KEY,
            cession_amount  REAL NOT NULL,           -- millions USD
            FOREIGN KEY(event_id) REFERENCES catastrophe_events(event_id)
        );
        """
    )

    # Pre-computed yearly net loss summary (handy but not strictly required)
    cur.execute(
        """
        CREATE TABLE yearly_catastrophe_summary (
            calendar_year    INTEGER PRIMARY KEY,
            net_pre_tax_loss REAL NOT NULL           -- net after recoveries & cessions (millions USD)
        );
        """
    )


def _insert_event(cur: sqlite3.Cursor, name: str, date: str, year: int, gross: float,
                 recovery: float, cession: float):
    """Helper – insert a single catastrophe event and its adjustments."""
    cur.execute(
        """INSERT INTO catastrophe_events (event_name, event_date, calendar_year, gross_loss)
               VALUES (?, ?, ?, ?);""",
        (name, date, year, gross),
    )
    event_id = cur.lastrowid
    cur.execute(
        """INSERT INTO reinsurance_recoveries (event_id, recovery_amount) VALUES (?, ?);""",
        (event_id, recovery),
    )
    cur.execute(
        """INSERT INTO corporate_cessions (event_id, cession_amount) VALUES (?, ?);""",
        (event_id, cession),
    )


def _populate_core_years(cur: sqlite3.Cursor):
    """Populate 2006-2010 with the exact data required for the task."""
    # --- 2010 --- expected net total 571.1
    _insert_event(cur, "Hurricane X", "2010-03-15", 2010, 300.0, 20.0, 10.0)   # net 270.0
    _insert_event(cur, "Flood Y",     "2010-09-20", 2010, 350.0, 30.0, 18.9)   # net 301.1

    # --- 2009 --- expected net total 67.4
    _insert_event(cur, "Winter Storm Alpha", "2009-01-10", 2009, 40.0, 3.0, 4.2)  # net 32.8
    _insert_event(cur, "Typhoon Beta",       "2009-10-02", 2009, 40.0, 2.0, 3.4)  # net 34.6

    # --- 2008 --- expected net total 364.3
    _insert_event(cur, "Hurricane Gamma", "2008-05-22", 2008, 200.0, 15.0, 6.5)   # net 178.5
    _insert_event(cur, "Windstorm Delta", "2008-11-08", 2008, 190.0, 2.0, 2.2)    # net 185.8

    # --- 2007 --- expected net total 160.0
    _insert_event(cur, "Wildfire Epsilon", "2007-07-14", 2007, 110.0, 5.0, 5.0)  # net 100.0
    _insert_event(cur, "Flood Zeta",       "2007-12-03", 2007, 70.0, 5.0, 5.0)   # net 60.0

    # --- 2006 --- expected net total 287.9
    _insert_event(cur, "Earthquake Eta", "2006-04-11", 2006, 160.0, 5.0, 5.0)     # net 150.0
    _insert_event(cur, "Cyclone Theta",   "2006-09-27", 2006, 145.0, 4.0, 3.1)    # net 137.9


def _populate_decoy_data(cur: sqlite3.Cursor):
    """Insert extra rows that are NOT needed for the target answer (noise)."""
    # 2011 – small, irrelevant events (makes exploration harder)
    _insert_event(cur, "Minor Storm Iota", "2011-02-08", 2011, 25.0, 2.0, 1.0)
    _insert_event(cur, "Hailstorm Kappa",  "2011-06-19", 2011, 15.0, 1.0, 0.5)

    # 2005 – data outside the 5-year window
    _insert_event(cur, "Flood Lambda",     "2005-03-30", 2005, 180.0, 10.0, 8.0)


def _compute_and_store_yearly_summary(cur: sqlite3.Cursor):
    """Aggregate net losses by year and cache the result into the summary table."""
    # Net = gross - recovery - cession
    cur.execute(
        """INSERT INTO yearly_catastrophe_summary (calendar_year, net_pre_tax_loss)
           SELECT calendar_year,
                  ROUND(SUM(gross_loss - r.recovery_amount - c.cession_amount), 1) AS net_loss
             FROM catastrophe_events e
             JOIN reinsurance_recoveries r USING(event_id)
             JOIN corporate_cessions    c USING(event_id)
         GROUP BY calendar_year;"""
    )


def _generate_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _make_schema(cur)
    _populate_core_years(cur)
    _populate_decoy_data(cur)
    _compute_and_store_yearly_summary(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer catastrophe data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    _generate_database(args.output)


if __name__ == "__main__":
    main()
