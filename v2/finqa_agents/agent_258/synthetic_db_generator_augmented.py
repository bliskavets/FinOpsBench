import argparse
import os
import sqlite3
from pathlib import Path


def create_augmented_database(db_path: str):
    """Create a richer SQLite schema with multiple tables and distracting data.

    The augmented schema purposefully adds relational indirection and
    additional "noise" rows so that an agent has to follow a multi-step path
    to obtain the required numbers.  Nevertheless, the ground-truth answer
    (total cash returned to shareholders in 2012 = 724) remains retrievable
    through the shareholder-return events recorded for that year.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            category    TEXT    NOT NULL,          -- e.g. 'shareholder_return', 'operation'
            subcategory TEXT    NOT NULL,          -- e.g. 'dividends', 'share_repurchases'
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id    INTEGER NOT NULL,
            direction   TEXT    NOT NULL CHECK(direction IN ('inflow','outflow')),
            amount      REAL    NOT NULL,          -- stored as *absolute* value
            FOREIGN KEY (event_id) REFERENCES financial_events(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Data population
    # ------------------------------------------------------------------
    events = [
        # --- 2012 shareholder-return events (the only ones relevant to the answer) ---
        (2012, 'shareholder_return', 'dividends', 'Cash dividends declared for common shareholders'),
        (2012, 'shareholder_return', 'share_repurchases', 'Open-market repurchase of common shares'),

        # --- 2012 operational / OCI events (noise) ---
        (2012, 'operation', 'net_income', 'Net income generated during the period'),
        (2012, 'oci', 'cash_flow_hedge', 'Net change in cash-flow hedges'),

        # --- Other years (more noise) ------------------------------------------------
        (2011, 'shareholder_return', 'dividends', 'Prior-year dividends'),
        (2011, 'shareholder_return', 'share_repurchases', 'Prior-year share buy-backs'),
        (2013, 'shareholder_return', 'dividends', 'Subsequent-year dividends'),
        (2013, 'operation', 'net_income', 'Following-year net income'),
    ]

    # Insert the events and capture generated primary keys so we can link
    event_ids = []
    for evt in events:
        cur.execute(
            "INSERT INTO financial_events (year, category, subcategory, description) VALUES (?,?,?,?);",
            evt,
        )
        event_ids.append(cur.lastrowid)

    # Map event_id to the cash amount / direction entries we want
    # We store amounts as *positive* numbers and rely on the 'direction'
    # column to indicate outflow vs inflow.
    cash_rows = [
        # Relevant 2012 outflows
        (event_ids[0], 'outflow', 497.0),   # dividends (cash leaving the firm)
        (event_ids[1], 'outflow', 227.0),   # share repurchase outflow

        # Noise for 2012
        (event_ids[2], 'inflow', 68.0),     # net income is an inflow
        (event_ids[3], 'outflow', 6.0),     # small OCI cash-flow hedge adjustment

        # Noise for 2011
        (event_ids[4], 'outflow', 450.0),
        (event_ids[5], 'outflow', 300.0),

        # Noise for 2013
        (event_ids[6], 'outflow', 600.0),
        (event_ids[7], 'inflow', 120.0),
    ]

    cur.executemany(
        "INSERT INTO cash_transactions (event_id, direction, amount) VALUES (?,?,?);",
        cash_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate **augmented** synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path at which the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")