import argparse
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Augmented synthetic database generator
# ---------------------------------------------------------------------------
# Compared with the simple version, we split the contractual-obligations data
# across multiple related tables and add a handful of "distractor" entities
# that are NOT required for answering the target question but will make the
# schema look more realistic and harder to navigate for an agent.
# ---------------------------------------------------------------------------

# Core contractual-obligations data (amounts in millions)
CONTRACTUAL_OBLIGATIONS: List[Tuple[str, float, float, float, float, float]] = [
    ("long-term debt", 323.6, 7.2, 7.2, 202.9, 106.3),
    ("fixed rate interest", 38.6, 4.6, 8.1, 7.2, 18.7),
    ("operating leases", 37.4, 19.5, 7.9, 4.2, 5.8),
    ("purchase obligations", 150.8, 141.4, 5.8, 3.6, 2014.0),  # huge >5y amount (intentional)
    ("pension and post-retirement obligations", 66.0, 0.9, 9.5, 8.6, 47.0),
]

# A few extra categories that are irrelevant to the target question but will
# live in the same tables so that an agent has to pick the correct one.
DISTRACTOR_CATEGORIES: List[Tuple[str, float, float, float, float, float]] = [
    ("warranty reserves", 12.4, 4.0, 3.0, 2.4, 3.0),
    ("contingent liabilities", 25.0, 0.0, 5.0, 10.0, 10.0),
]

ALL_CATEGORIES = CONTRACTUAL_OBLIGATIONS + DISTRACTOR_CATEGORIES

# Additional, non-essential tables ------------------------------------------------
SHARE_REPURCHASES = [
    # year, shares (millions), total_cost (millions)
    (2015, 2.1, 75.0),
    (2016, 3.273109, 135.2),
    (2017, 0.0, 0.0),  # placeholder for forecast year
]

ACQUISITIONS = [
    # year, target_name, price (millions)
    (2016, "Aquasana", 87.5),
    (2015, "FilterCo", 33.2),
]


# ---------------------------------------------------------------------------
# Database construction helpers
# ---------------------------------------------------------------------------

def build_schema(cur: sqlite3.Cursor):
    # Contractual obligations schema (split into three related tables)
    cur.execute("DROP TABLE IF EXISTS obligation_categories")
    cur.execute(
        """
        CREATE TABLE obligation_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            obligation_type TEXT DEFAULT 'contractual'
        )
        """,
    )

    cur.execute("DROP TABLE IF EXISTS obligation_totals")
    cur.execute(
        """
        CREATE TABLE obligation_totals (
            category_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        )
        """,
    )

    cur.execute("DROP TABLE IF EXISTS obligation_term_buckets")
    cur.execute(
        """
        CREATE TABLE obligation_term_buckets (
            category_id INTEGER NOT NULL,
            bucket TEXT NOT NULL,               -- e.g. '<1y', '1-2y', '3-5y', '>5y'
            bucket_amount REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        )
        """,
    )

    # Distractor, non-critical tables ------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS share_repurchases")
    cur.execute(
        """
        CREATE TABLE share_repurchases (
            year INTEGER PRIMARY KEY,
            shares_millions REAL,
            total_cost REAL
        )
        """,
    )

    cur.execute("DROP TABLE IF EXISTS acquisitions")
    cur.execute(
        """
        CREATE TABLE acquisitions (
            acquisition_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            target_name TEXT,
            price REAL
        )
        """,
    )


def populate_data(cur: sqlite3.Cursor):
    # Insert obligation categories and related numeric values
    for name, total, lt1, y1_2, y3_5, gt5 in ALL_CATEGORIES:
        cur.execute(
            "INSERT INTO obligation_categories (name) VALUES (?)", (name,),
        )
        category_id = cur.lastrowid
        cur.execute(
            "INSERT INTO obligation_totals (category_id, total_amount) VALUES (?, ?)",
            (category_id, total),
        )
        term_data = [
            ("<1y", lt1),
            ("1-2y", y1_2),
            ("3-5y", y3_5),
            (">5y", gt5),
        ]
        cur.executemany(
            "INSERT INTO obligation_term_buckets (category_id, bucket, bucket_amount) VALUES (?, ?, ?)",
            [(category_id, bucket, amount) for bucket, amount in term_data],
        )

    # Populate distractor tables
    cur.executemany(
        "INSERT INTO share_repurchases (year, shares_millions, total_cost) VALUES (?, ?, ?)",
        SHARE_REPURCHASES,
    )
    cur.executemany(
        "INSERT INTO acquisitions (year, target_name, price) VALUES (?, ?, ?)",
        ACQUISITIONS,
    )


def build_db(db_path: str = "synthetic_finance.db"):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    build_schema(cur)
    populate_data(cur)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database file that will be generated",
    )
    args = parser.parse_args()
    build_db(args.output)


if __name__ == "__main__":
    main()
