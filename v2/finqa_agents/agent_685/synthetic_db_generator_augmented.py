import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Synthetic Database Generator – AUGMENTED VERSION (Step 5)
========================================================
This script produces a *richer* SQLite database than the minimal one created in
`synthetic_db_generator.py`.  The goal is to make the reasoning path toward the
final answer longer and noisier, while *still* keeping that answer obtainable
with the correct chain-of-thought.

Schema Overview
---------------
1. asset_classes
      id              INTEGER PRIMARY KEY
      name            TEXT UNIQUE               -- e.g. "Fixed Income"

2. acquisitions
      id              INTEGER PRIMARY KEY
      counterparty    TEXT                      -- name of the seller / counter-party
      acquisition     TEXT                      -- short label of the deal
      asset_class_id  INTEGER REFERENCES asset_classes(id)
      year            INTEGER
      description     TEXT

3. flows
      id              INTEGER PRIMARY KEY
      acquisition_id  INTEGER REFERENCES acquisitions(id)
      flow_dir        TEXT                      -- "inflow" | "outflow"
      amount_billion  REAL                      -- signed magnitude, in USD bn

Only *some* of these rows are relevant for the target Q&A; the rest are decoys.
"""

# --------------------------- helper data ------------------------------------
ASSET_CLASSES: List[str] = [
    "Fixed Income",
    "Liquidity Products",
    "Equity",
    "Alternative Investments",
]

# Relevant acquisitions for the question (2014)
KEY_ACQS: List[Tuple[str, str, str, int, str, float]] = [
    # counterparty, acquisition, asset_class, year, description, inflow amount
    (
        "Deutsche Asset & Wealth Management",
        "Stable Value Business",
        "Fixed Income",
        2014,
        "Acquisition of Deutsche AWM stable value business (fixed-income products)",
        19.0,
    ),
    (
        "RBS Asset Management",
        "Money-Market Funds",
        "Liquidity Products",
        2014,
        "Acquisition of RBS AM money-market funds (liquidity products)",
        6.0,
    ),
]

# Some additional, irrelevant (noise) acquisitions
NOISE_ACQS: List[Tuple[str, str, str, int, str, float]] = [
    (
        "Alpha Capital",
        "Real-Estate Portfolio",
        "Alternative Investments",
        2014,
        "Purchase of diversified RE portfolio",
        4.2,
    ),
    (
        "Beta Investments",
        "ETF Business",
        "Equity",
        2015,
        "Acquisition of low-cost ETF platform",
        8.7,
    ),
    (
        "Gamma Partners",
        "High-Yield Desk",
        "Fixed Income",
        2015,
        "Purchase of HY trading unit",
        2.5,
    ),
    (
        "Delta Advisors",
        "Emerging-Markets Fund",
        "Equity",
        2013,
        "Seed acquisition of EM active fund",
        1.1,
    ),
    (
        "Epsilon Group",
        "Cash-Management Line",
        "Liquidity Products",
        2016,
        "Acquisition of corporate cash-management business",
        5.0,
    ),
]

# --------------------------- database builder -------------------------------

def build_db(db_path: str):
    """Create (or overwrite) the SQLite DB at *db_path* with the augmented schema
    and data defined above."""

    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop existing tables for idempotency
        cur.executescript(
            """
            DROP TABLE IF EXISTS flows;
            DROP TABLE IF EXISTS acquisitions;
            DROP TABLE IF EXISTS asset_classes;
            """
        )

        # Create tables
        cur.execute(
            """
            CREATE TABLE asset_classes (
                id   INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE acquisitions (
                id              INTEGER PRIMARY KEY,
                counterparty    TEXT NOT NULL,
                acquisition     TEXT NOT NULL,
                asset_class_id  INTEGER NOT NULL,
                year            INTEGER NOT NULL,
                description     TEXT,
                FOREIGN KEY(asset_class_id) REFERENCES asset_classes(id)
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE flows (
                id              INTEGER PRIMARY KEY,
                acquisition_id  INTEGER NOT NULL,
                flow_dir        TEXT CHECK(flow_dir IN ('inflow','outflow')),
                amount_billion  REAL NOT NULL,
                FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)
            );
            """
        )

        # Insert asset classes and map to IDs
        asset_id_map = {}
        for name in ASSET_CLASSES:
            cur.execute("INSERT INTO asset_classes (name) VALUES (?);", (name,))
            asset_id_map[name] = cur.lastrowid

        # Helper to insert acquisitions + flow rows
        def insert_acq(row: Tuple[str, str, str, int, str, float]):
            counterparty, acquisition, asset_class, year, desc, inflow_amt = row
            ac_id = asset_id_map[asset_class]
            cur.execute(
                """
                INSERT INTO acquisitions (counterparty, acquisition, asset_class_id, year, description)
                VALUES (?,?,?,?,?);
                """,
                (counterparty, acquisition, ac_id, year, desc),
            )
            new_id = cur.lastrowid
            # Every listed amount is an INFLOW for our purposes
            cur.execute(
                """
                INSERT INTO flows (acquisition_id, flow_dir, amount_billion)
                VALUES (?,?,?);
                """,
                (new_id, "inflow", inflow_amt),
            )

        # Populate both key and noise acquisitions
        for row in KEY_ACQS + NOISE_ACQS:
            insert_acq(row)

        conn.commit()

        # We also sprinkle some additional OUTFLOW noise per acquisition
        # (small amounts, irrelevant to the main question)
        cur.executemany(
            """
            INSERT INTO flows (acquisition_id, flow_dir, amount_billion)
            VALUES (?, 'outflow', ?);
            """,
            [
                (1, -0.8),
                (2, -0.3),
                (3, -0.1),
                (4, -0.4),
                (5, -0.2),
                (6, -0.6),
            ],
        )
        conn.commit()

        print(f"Augmented synthetic DB created at {db_path}")


# --------------------------- CLI entry-point --------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)
