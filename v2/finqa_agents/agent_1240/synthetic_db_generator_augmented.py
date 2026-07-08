import argparse
import sqlite3
import os
from datetime import date

"""
This generator builds a richer finance-themed database than the minimal one
used in the earlier stage.  It now models multiple acquisitions, line-item
financial information per acquisition, and some extra distraction tables that
are NOT needed to answer the question but increase schema/row complexity.

Relevant path to the answer:
  acquisitions           -> locate Implex acquisition (target_name = "Implex")
  acquisition_financials -> pull Goodwill & Net Assets line-items (amount_millions)

Everything else is noise for an uninformed agent.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Master acquisitions table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            acquisition_id INTEGER PRIMARY KEY,
            target_name     TEXT NOT NULL,
            announcement_dt TEXT NOT NULL,     -- ISO date string
            close_dt        TEXT               -- may be NULL if not closed yet
        )
        """
    )

    # Individual line-items for each acquisition (one-to-many)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_financials (
            id               INTEGER PRIMARY KEY,
            acquisition_id   INTEGER NOT NULL,
            item_name        TEXT NOT NULL,
            amount_millions  REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(acquisition_id)
        )
        """
    )

    # Additional distraction table: FX rates for random currencies
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            asof_dt  TEXT NOT NULL,
            ccy      TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            PRIMARY KEY(asof_dt, ccy)
        )
        """
    )

    # Distraction table: quarterly EPS of the parent company
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_eps (
            fiscal_qtr TEXT PRIMARY KEY,
            eps_diluted REAL NOT NULL
        )
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

def seed_fx_rates(conn: sqlite3.Connection):
    cur = conn.cursor()
    rates = [
        ("2023-12-31", "EUR", 1.10),
        ("2023-12-31", "JPY", 0.0071),
        ("2023-12-31", "GBP", 1.27),
    ]
    cur.executemany("INSERT OR REPLACE INTO fx_rates VALUES (?,?,?)", rates)
    conn.commit()


def seed_quarterly_eps(conn: sqlite3.Connection):
    cur = conn.cursor()
    eps_rows = [
        ("2023Q4", 2.31),
        ("2023Q3", 2.19),
        ("2023Q2", 2.08),
        ("2023Q1", 1.95),
    ]
    cur.executemany("INSERT OR REPLACE INTO quarterly_eps VALUES (?, ?)", eps_rows)
    conn.commit()


def seed_acquisitions(conn: sqlite3.Connection):
    cur = conn.cursor()

    acquisitions = [
        (1, "Implex", "2004-04-23", "2004-04-23"),  # the one we care about
        (2, "OrthoGen", "2005-09-15", "2006-01-10"),  # distractor
        (3, "MedAxis", "2003-11-02", "2004-02-20"),   # distractor
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO acquisitions (acquisition_id, target_name, announcement_dt, close_dt) VALUES (?,?,?,?)",
        acquisitions,
    )

    # Financial line-items for each acquisition --------------------------------
    fin_rows = []

    # Implex detailed line items (exact numbers from the scenario)
    implex_items = [
        ("current assets", 23.1),
        ("property plant and equipment", 4.5),
        ("core technology", 3.6),
        ("developed technology", 103.9),
        ("other assets", 14.4),
        ("goodwill", 61.0),
        ("total assets acquired", 210.5),
        ("current liabilities", 14.1),
        ("deferred taxes", 43.3),
        ("total liabilities assumed", 57.4),
        ("net assets acquired", 153.1),
    ]
    fin_rows.extend([(None, 1, name, amt) for name, amt in implex_items])

    # OrthoGen fake data (numbers invented)
    orthogen_items = [
        ("current assets", 45.2),
        ("goodwill", 28.7),
        ("net assets acquired", 110.4),
    ]
    fin_rows.extend([(None, 2, name, amt) for name, amt in orthogen_items])

    # MedAxis fake data
    medaxis_items = [
        ("current assets", 30.0),
        ("goodwill", 12.0),
        ("net assets acquired", 70.0),
    ]
    fin_rows.extend([(None, 3, name, amt) for name, amt in medaxis_items])

    cur.executemany(
        "INSERT INTO acquisition_financials (id, acquisition_id, item_name, amount_millions) VALUES (?,?,?,?)",
        fin_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to the sqlite DB file to create")
    args = parser.parse_args()

    # Always start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_acquisitions(conn)
        seed_fx_rates(conn)
        seed_quarterly_eps(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
