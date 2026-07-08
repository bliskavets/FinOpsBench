import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script produces a *richer* SQLite database than the minimal version.
Its purpose is to make the data landscape noisier and the retrieval path
longer, yet still keep all information required to answer the original
question:

    "As of December 31, 2012 what was the percentage change in net reserves
     from 2011?"

Key design ideas for the augmented DB:
1.  A single wide table is replaced with multiple generic tables that blend
    relevant rows with a large amount of irrelevant financial data.
2.  The relevant net–reserve values are recorded as a *line-item* inside a
    generic `financial_line_items` table (one row per item & year).
3.  Additional noise tables (`noise_transactions`, `policy_exposures`) are
    created so that an agent must identify the correct abstraction layer via
    the provided tools rather than querying every table.

Schema (overview)
=================
financial_line_items
    id               INTEGER  PK
    year             INTEGER
    category         TEXT      -- e.g. "A&E", "Life", "Auto"
    line_item        TEXT      -- e.g. "net_reserves", "gross_reserves", ...
    value_millions   REAL

noise_transactions            # completely irrelevant to the task
    id               INTEGER PK
    tx_date          TEXT (ISO-8601)
    counterparty     TEXT
    amount_usd       REAL
    description      TEXT

policy_exposures              # also irrelevant
    policy_id        INTEGER PK
    inception_year   INTEGER
    insured_sector   TEXT
    estimated_limit  REAL

Only the rows inside `financial_line_items` with:
    category == "A&E" AND line_item == "net_reserves"
are ultimately useful for the target question.
"""

###############################################################################
#                               DATA DEFINITIONS                             #
###############################################################################

# Authoritative A&E net-reserve figures extracted from the disclosure (USD mm)
_AE_NET_RESERVES = {
    2010: 532.9,
    2011: 480.2,
    2012: 425.7,
}

# Complementary A&E line items (included for completeness / extra hops)
_AE_OTHER_LINE_ITEMS = {
    2010: {
        "case_reserves_reported": 135.4,
        "additional_case": 116.1,
        "direct_case": 38.9,
        "ibnr": 264.4,
        "gross_reserves": 554.8,
        "reinsurance_receivable": -21.9,
    },
    2011: {
        "case_reserves_reported": 145.6,
        "additional_case": 102.9,
        "direct_case": 40.6,
        "ibnr": 210.9,
        "gross_reserves": 499.9,
        "reinsurance_receivable": -19.8,
    },
    2012: {
        "case_reserves_reported": 138.4,
        "additional_case": 90.6,
        "direct_case": 36.7,
        "ibnr": 177.1,
        "gross_reserves": 442.8,
        "reinsurance_receivable": -17.1,
    },
}

###############################################################################
#                               DB FUNCTIONS                                 #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Generic financial line‐item table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_line_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            category        TEXT NOT NULL,
            line_item       TEXT NOT NULL,
            value_millions  REAL NOT NULL
        );
        """
    )

    # Table filled with irrelevant noise – transactions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS noise_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_date TEXT,
            counterparty TEXT,
            amount_usd REAL,
            description TEXT
        );
        """
    )

    # Another noise table – policy exposure metadata
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS policy_exposures (
            policy_id INTEGER PRIMARY KEY AUTOINCREMENT,
            inception_year INTEGER,
            insured_sector TEXT,
            estimated_limit REAL
        );
        """
    )

    conn.commit()


def seed_financial_items(conn: sqlite3.Connection) -> None:
    """Insert both relevant A&E rows and lots of irrelevant ones."""
    cur = conn.cursor()

    # Insert authoritative A&E net reserve rows
    for yr, val in _AE_NET_RESERVES.items():
        cur.execute(
            """
            INSERT INTO financial_line_items (year, category, line_item, value_millions)
            VALUES (?, 'A&E', 'net_reserves', ?)
            ;
            """,
            (yr, val),
        )

    # Insert complementary (but not strictly needed) A&E line items
    for yr, line_dict in _AE_OTHER_LINE_ITEMS.items():
        for li, v in line_dict.items():
            cur.execute(
                """
                INSERT INTO financial_line_items (year, category, line_item, value_millions)
                VALUES (?, 'A&E', ?, ?)
                ;
                """,
                (yr, li, v),
            )

    # Generate lots of noise: other categories and years
    random.seed(42)
    categories = ["Life", "Auto", "Property", "Marine"]
    line_items = [
        "net_reserves",
        "gross_reserves",
        "written_premiums",
        "earned_premiums",
        "loss_ratio",
    ]
    years = list(range(2007, 2015))

    for yr in years:
        for cat in categories:
            for li in line_items:
                # Skip potentially overlapping (A&E net reserves already inserted)
                if cat == "A&E" and li == "net_reserves" and yr in _AE_NET_RESERVES:
                    continue
                value = round(random.uniform(10.0, 900.0), 1)
                cur.execute(
                    """
                    INSERT INTO financial_line_items (year, category, line_item, value_millions)
                    VALUES (?, ?, ?, ?)
                    ;
                    """,
                    (yr, cat, li, value),
                )

    conn.commit()


def seed_noise_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Populate noise_transactions with random rows
    start_date = datetime(2005, 1, 1)
    for _ in range(500):
        tx_date = start_date + timedelta(days=random.randint(0, 4000))
        counterparty = random.choice(["ABC Corp", "Globex", "Soylent", "Initech", "Umbrella"])
        amount = round(random.uniform(-5_000_000, 5_000_000), 2)
        description = random.choice([
            "Inter-company settlement",
            "Claim reimbursement",
            "Premium payment",
            "Investment sweep",
            "Capital contribution",
        ])
        cur.execute(
            """
            INSERT INTO noise_transactions (tx_date, counterparty, amount_usd, description)
            VALUES (?, ?, ?, ?);
            """,
            (tx_date.date().isoformat(), counterparty, amount, description),
        )

    # Populate policy_exposures with random rows
    sectors = ["Mining", "Healthcare", "Tech", "Manufacturing", "Retail"]
    for _ in range(200):
        inception_year = random.randint(1990, 2020)
        sector = random.choice(sectors)
        limit = round(random.uniform(1.0, 250.0), 1)  # in millions
        cur.execute(
            """
            INSERT INTO policy_exposures (inception_year, insured_sector, estimated_limit)
            VALUES (?, ?, ?);
            """,
            (inception_year, sector, limit),
        )

    conn.commit()


def generate_db(output_path: str = "synthetic_finance.db") -> None:
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        seed_financial_items(conn)
        seed_noise_tables(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
