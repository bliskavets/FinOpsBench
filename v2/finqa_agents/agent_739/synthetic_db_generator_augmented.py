import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py  (FIXED)
====================================
Creates a richer SQLite database that still retains the facts necessary to
answer the question «What percentage of the total purchase price
consideration was identifiable intangible assets (Synopsys–Synplicity deal)?»

Root-cause of previous failure
------------------------------
The base environment already created a table named `acquisitions` with a
*different* column layout.  When this augmented script tried to `INSERT` using
(columns) `acquirer_id`, `target_id`, … SQLite raised
`OperationalError: table acquisitions has no column named acquirer_id`.

Solution
--------
If an older DB file is present we *delete* it before building the new,
normalised schema.  This guarantees a clean slate and avoids the schema
mismatch.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_clean_db(db_path: str) -> None:
    """Remove the file at *db_path* if it already exists so we can create a
    fresh database with the augmented schema."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # Companies
    cur.execute(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );
        """
    )

    # Acquisitions – uses foreign keys to companies
    cur.execute(
        """
        CREATE TABLE acquisitions (
            acquisition_id            INTEGER PRIMARY KEY,
            acquirer_id               INTEGER NOT NULL,
            target_id                 INTEGER NOT NULL,
            fiscal_year               INTEGER NOT NULL,
            total_purchase_price_usd  REAL    NOT NULL,
            FOREIGN KEY (acquirer_id) REFERENCES companies(company_id),
            FOREIGN KEY (target_id)   REFERENCES companies(company_id)
        );
        """
    )

    # Allocation items (break-down of purchase price)
    cur.execute(
        """
        CREATE TABLE allocation_items (
            allocation_id  INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            category       TEXT    NOT NULL,
            amount_usd     REAL    NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(acquisition_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Insert helpers
# ---------------------------------------------------------------------------

def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def _insert_acquisition(
    cur: sqlite3.Cursor,
    acquirer: str,
    target: str,
    fiscal_year: int,
    total_purchase_price_usd: float,
    allocation_breakdown: List[Tuple[str, float]],
):
    acquirer_id = _insert_company(cur, acquirer)
    target_id = _insert_company(cur, target)

    cur.execute(
        """
        INSERT INTO acquisitions (
            acquirer_id, target_id, fiscal_year, total_purchase_price_usd
        ) VALUES (?, ?, ?, ?);
        """,
        (acquirer_id, target_id, fiscal_year, total_purchase_price_usd),
    )
    acquisition_id = cur.lastrowid

    # Allocation rows
    for category, amount in allocation_breakdown:
        cur.execute(
            """
            INSERT INTO allocation_items (
                acquisition_id, category, amount_usd
            ) VALUES (?, ?, ?);
            """,
            (acquisition_id, category, float(amount)),
        )


# ---------------------------------------------------------------------------
# Build whole DB
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str) -> None:
    _ensure_clean_db(db_path)

    # Create connection *after* potential removal so we get a brand-new file
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(conn)

    # ------------------------------------------------------------
    # 1) Ground-truth record – Synopsys ▸ Synplicity (FY-2008)
    # ------------------------------------------------------------
    SYN_TOTAL = 192_803_000  # USD
    syn_intangible_breakdown = [
        ("Developed Technology",   35_000_000),
        ("Customer Relationships", 25_000_000),
        ("Trade Names",            15_000_000),
        ("Backlog",                 5_000_000),
    ]  # Sum = 80M USD

    _insert_acquisition(
        cur,
        acquirer="Synopsys",
        target="Synplicity",
        fiscal_year=2008,
        total_purchase_price_usd=SYN_TOTAL,
        allocation_breakdown=syn_intangible_breakdown,
    )

    # ------------------------------------------------------------
    # 2) Distractor acquisitions with random figures
    # ------------------------------------------------------------
    random.seed(42)
    distractors = [
        ("AlphaTech", "BetaSoft"),
        ("GammaCorp", "DeltaWare"),
        ("Epsilon LLC", "Zeta Systems"),
        ("Omicron Holdings", "Lambda Innovations"),
    ]

    categories_pool = [
        "Developed Technology",
        "Customer Relationships",
        "Trade Names",
        "Backlog",
        "Goodwill",
        "PP&E",
        "Deferred Tax Asset",
    ]

    for acquirer, target in distractors:
        fiscal_year = random.randint(2005, 2015)
        total_price = random.randint(50, 500) * 1_000_000  # 50–500 M USD

        # Create 3–6 allocation rows per distractor
        num_items = random.randint(3, 6)
        allocation_breakdown: List[Tuple[str, float]] = []
        remaining_allocation = int(total_price * random.uniform(0.3, 0.7))
        for i in range(num_items):
            if i == num_items - 1:
                amount = remaining_allocation
            else:
                amount = random.randint(1_000_000, remaining_allocation // (num_items - i))
                remaining_allocation -= amount
            allocation_breakdown.append((random.choice(categories_pool), float(amount)))

        _insert_acquisition(
            cur,
            acquirer=acquirer,
            target=target,
            fiscal_year=fiscal_year,
            total_purchase_price_usd=total_price,
            allocation_breakdown=allocation_breakdown,
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Generate the augmented synthetic database."""
    parser = argparse.ArgumentParser(description="Generate augmented finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create/overwrite.",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
