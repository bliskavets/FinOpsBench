import argparse
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator for the MarketAxess / Greenline
acquisition scenario.

Compared to the simple version (single‐table design), this script builds a
richer relational schema that introduces multiple acquisitions, reference
lookup tables, and some distracting supplemental data.  Agents must therefore
traverse several hops (JOINs) to obtain the figures required to answer:

    "What percentage of the purchase price makes up other assets including
     investment in tradehelm (for the Greenline acquisition)?"

Schema (high-level)
-------------------
1) acquisitions
      id PK, name, close_date, total_purchase_price, currency, notes

2) allocation_categories
      id PK, name UNIQUE

3) acquisition_allocation
      id PK, acquisition_id -> acquisitions.id,
      category_id -> allocation_categories.id,
      amount (in thousands of the acquisition's currency)

4) currency_rates  (irrelevant to the final answer; added for extra noise)
      obs_date, currency, rate_to_usd

The answer is still derivable but now requires:
   a) find the acquisition id for "Greenline …";
   b) look up the allocation category id for
      "other assets including investment in tradehelm";
   c) retrieve its amount from acquisition_allocation;
   d) fetch total_purchase_price from acquisitions;
   e) compute the ratio.

Usage:
    python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

def create_tables(cur: sqlite3.Cursor) -> None:
    # Enable FK support (off by default in SQLite prior to 3.37 when using
    # the C API; set defensively here).
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL,
            close_date TEXT,
            total_purchase_price REAL NOT NULL, -- stored in thousands
            currency TEXT NOT NULL DEFAULT 'USD',
            notes   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allocation_categories (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_allocation (
            id            INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            amount         REAL NOT NULL, -- in thousands, sign preserved
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (category_id)    REFERENCES allocation_categories(id)
        );
        """
    )

    # A decoy / noise table that is irrelevant for the computation but may
    # distract naïve agents.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_rates (
            obs_date TEXT,
            currency TEXT,
            rate_to_usd REAL,
            PRIMARY KEY (obs_date, currency)
        );
        """
    )


def seed_categories(cur: sqlite3.Cursor) -> None:
    categories: List[str] = [
        "cash",
        "accounts receivable",
        "amortizable intangibles",
        "goodwill",
        "deferred tax assets net",
        "other assets including investment in tradehelm",
        "accounts payable accrued expenses and deferred revenue",
        # a few extra categories acting as red-herrings -----------------
        "in-process R&D",
        "contingent consideration",
        "employee compensation liabilities",
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO allocation_categories (name) VALUES (?);",
        [(c,) for c in categories],
    )


def seed_acquisitions(cur: sqlite3.Cursor) -> None:
    acquisitions_data: List[Tuple[int, str, str, float, str, str]] = [
        (
            1,
            "Greenline Financial Technologies Acquisition",
            "2008-03-05",
            42418.0,
            "USD",
            "Purchase of Greenline Financial Technologies, Inc. by MarketAxess Holdings.",
        ),
        (
            2,
            "ABC Tech Ltd Acquisition",
            "2010-07-15",
            100000.0,
            "USD",
            "Fictitious acquisition added to complicate the environment.",
        ),
        (
            3,
            "Lambda Analytics Merger",
            "2012-11-30",
            58500.0,
            "EUR",
            "Another fictitious deal denominated in EUR.",
        ),
    ]

    cur.executemany(
        """
        INSERT OR IGNORE INTO acquisitions
            (id, name, close_date, total_purchase_price, currency, notes)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        acquisitions_data,
    )


def get_category_id(cur: sqlite3.Cursor, category_name: str) -> int:
    cur.execute("SELECT id FROM allocation_categories WHERE name = ?;", (category_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{category_name}' not found; DB seed failure.")
    return int(row[0])


def seed_allocation_lines(cur: sqlite3.Cursor) -> None:
    """Insert allocation line-items for each acquisition."""

    # Helper: map category names to id for convenience ----------------------
    cur.execute("SELECT id, name FROM allocation_categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # Allocation for Greenline (acquisition_id = 1) -------------------------
    greenline_rows = [
        (1, cat_map["cash"], 6406.0),
        (1, cat_map["accounts receivable"], 2139.0),
        (1, cat_map["amortizable intangibles"], 8330.0),
        (1, cat_map["goodwill"], 29405.0),
        (1, cat_map["deferred tax assets net"], 3410.0),
        (1, cat_map["other assets including investment in tradehelm"], 1429.0),
        (1, cat_map["accounts payable accrued expenses and deferred revenue"], -8701.0),
    ]

    # Allocation for ABC Tech (acquisition_id = 2) --------------------------
    abc_rows = [
        (2, cat_map["cash"], 12000.0),
        (2, cat_map["goodwill"], 65000.0),
        (2, cat_map["in-process R&D"], 5000.0),
        (2, cat_map["contingent consideration"], 3000.0),
        (2, cat_map["employee compensation liabilities"], -4000.0),
        (2, cat_map["accounts receivable"], 8000.0),
    ]

    # Allocation for Lambda Analytics (acquisition_id = 3) ------------------
    lambda_rows = [
        (3, cat_map["cash"], 4500.0),
        (3, cat_map["goodwill"], 38000.0),
        (3, cat_map["amortizable intangibles"], 9000.0),
        (3, cat_map["deferred tax assets net"], 3200.0),
        (3, cat_map["accounts payable accrued expenses and deferred revenue"], -6200.0),
    ]

    cur.executemany(
        """
        INSERT INTO acquisition_allocation (acquisition_id, category_id, amount)
        VALUES (?, ?, ?);
        """,
        greenline_rows + abc_rows + lambda_rows,
    )


def seed_currency_rates(cur: sqlite3.Cursor) -> None:
    # Add a handful of arbitrary FX rates for noise.
    rates = [
        ("2008-03-05", "USD", 1.0),
        ("2008-03-05", "EUR", 1.53),
        ("2010-07-15", "USD", 1.0),
        ("2012-11-30", "EUR", 1.29),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currency_rates (obs_date, currency, rate_to_usd) VALUES (?, ?, ?);",
        rates,
    )


def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    create_tables(cur)
    seed_categories(cur)
    seed_acquisitions(cur)
    seed_allocation_lines(cur)
    seed_currency_rates(cur)
    conn.commit()


def main(output_path: str) -> None:
    conn = sqlite3.connect(output_path)
    try:
        build_db(conn)
        print(f"Augmented synthetic finance database generated at: {output_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    main(args.output)
