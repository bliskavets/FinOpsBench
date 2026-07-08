import argparse
import sqlite3
import os
from datetime import datetime

def generate_db(db_path: str):
    """Generate a minimal sqlite database containing the information required to
    compute the percentage of total identifiable net assets to the sum of
    identifiable net assets, identified intangible assets and goodwill for a
    specific acquisition.
    """
    # Remove existing DB if it already exists
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. acquisitions – meta information about each acquisition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id              INTEGER PRIMARY KEY,
            target_name     TEXT NOT NULL,
            purchase_date   TEXT NOT NULL,   -- ISO date string
            total_consideration REAL         -- not strictly required for the task
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. acquisition_assets – every line-item booked at acquisition date
    #    One row per asset / liability category per acquisition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisition_assets (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER NOT NULL,
            category        TEXT NOT NULL,    -- e.g. 'total_identifiable_net_assets'
            amount          REAL NOT NULL,    -- signed, in thousands USD
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions (id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate the tables with the SICOM Systems, Inc. acquisition
    # ------------------------------------------------------------------
    sicom_id = 1
    cur.execute(
        """INSERT INTO acquisitions (id, target_name, purchase_date, total_consideration)
            VALUES (?, ?, ?, ?)""",
        (
            sicom_id,
            "SICOM Systems, Inc.",
            "2018-10-17",
            409_201.0,   # USD thousands
        ),
    )

    asset_rows = [
        # category, amount (in thousands USD)
        ("cash_and_cash_equivalents",        7_540.0),
        ("property_and_equipment",           5_943.0),
        ("identified_intangible_assets",   188_294.0),
        ("other_assets",                    22_278.0),
        ("deferred_income_taxes",          -48_448.0),
        ("other_liabilities",              -31_250.0),
        ("total_identifiable_net_assets",  144_357.0),
        ("goodwill",                       264_844.0),
    ]

    cur.executemany(
        """INSERT INTO acquisition_assets (acquisition_id, category, amount)
            VALUES (?, ?, ?)""",
        [(sicom_id, cat, amt) for cat, amt in asset_rows],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be written.")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
