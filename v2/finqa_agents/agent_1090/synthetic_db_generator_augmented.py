import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple


###############################################################################
# Synthetic *augmented* finance database generator.
#
# Compared with the simple version (synthetic_db_generator.py) this one
# produces a richer schema that will force an agent to perform extra lookup
# steps (e.g. resolve surrogate keys, pick the right metric among many, etc.)
# while still containing – somewhere – the exact numbers required to answer
# the evaluation question.
###############################################################################


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec_script(cur: sqlite3.Cursor, sql: str) -> None:
    """Execute a multi-line SQL statement."""
    cur.executescript(sql)


def _populate_reference_tables(cur: sqlite3.Cursor) -> None:
    """Insert canonical rows in reference tables (products & regions)."""
    # 1️⃣  Product categories – we only *need* Printing Papers but add more.
    product_categories: List[Tuple[int, str]] = [
        (1, "Printing Papers"),
        (2, "Packaging Materials"),
        (3, "Pulp"),
        (4, "Industrial Chemicals"),  # distraction
    ]
    cur.executemany(
        "INSERT INTO product_categories(id, name) VALUES (?, ?);",
        product_categories,
    )

    # 2️⃣  Regions – we only *need* North America but add more.
    regions: List[Tuple[int, str]] = [
        (1, "North America"),
        (2, "Brazil"),
        (3, "Europe"),
        (4, "Asia Pacific"),
        (5, "Middle East"),  # distraction
    ]
    cur.executemany(
        "INSERT INTO regions(id, name) VALUES (?, ?);",
        regions,
    )


def _populate_financial_metrics(cur: sqlite3.Cursor) -> None:
    """Insert global product-level metrics (millions USD)."""
    # Mandatory rows for Printing Papers (ID 1) – real numbers
    printing_papers_metrics: List[Tuple[int, int, str, float]] = [
        (1, 2013, "sales", 6205.0),
        (1, 2014, "sales", 5720.0),  # <- critical
        (1, 2015, "sales", 5031.0),
    ]

    # Add some irrelevant (noise) metrics for the same category & others
    misc_metrics: List[Tuple[int, int, str, float]] = []

    rng = random.Random(42)  # deterministic noise
    for prod_id in (1, 2, 3, 4):
        for yr in (2012, 2013, 2014, 2015, 2016):
            # Skip the rows we already inserted for Printing Papers & metric=sales
            if prod_id == 1 and yr in (2013, 2014, 2015):
                continue
            # Random fake metrics
            misc_metrics.append((prod_id, yr, "sales", rng.uniform(3000, 9000)))
            misc_metrics.append((prod_id, yr, "operating_profit", rng.uniform(100, 900)))

    cur.executemany(
        "INSERT INTO financial_metrics(product_category_id, year, metric_name, value_millions) "
        "VALUES (?, ?, ?, ?);",
        printing_papers_metrics + misc_metrics,
    )


def _populate_region_product_sales(cur: sqlite3.Cursor) -> None:
    """Insert region-specific product sales (billions USD)."""

    # Essential rows for the evaluation path – Printing Papers / North America
    key_rows: List[Tuple[int, int, int, float]] = [
        # (region_id, product_category_id, year, amount_billion)
        (1, 1, 2013, 2.6),
        (1, 1, 2014, 2.1),  # <- critical value
        (1, 1, 2015, 1.9),
    ]

    # Distractor rows for other regions / products / years
    rng = random.Random(99)
    distractor_rows: List[Tuple[int, int, int, float]] = []
    for region_id in (1, 2, 3, 4, 5):
        for prod_id in (1, 2, 3, 4):
            for yr in (2012, 2013, 2014, 2015, 2016):
                # Skip already-inserted key rows
                if (region_id, prod_id, yr) in {
                    (1, 1, 2013),
                    (1, 1, 2014),
                    (1, 1, 2015),
                }:
                    continue
                # Fake numbers between 0.1 and 4.0 billion
                distractor_rows.append(
                    (region_id, prod_id, yr, round(rng.uniform(0.1, 4.0), 3))
                )

    cur.executemany(
        "INSERT INTO region_product_sales(region_id, product_category_id, year, amount_billion) "
        "VALUES (?, ?, ?, ?);",
        key_rows + distractor_rows,
    )


def build_augmented_database(db_path: Path) -> None:
    """Create a new SQLite database with a more comprehensive schema."""
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --------------------------------------------------------------
    # Schema definition
    # --------------------------------------------------------------
    _exec_script(
        cur,
        """
        PRAGMA foreign_keys = ON;

        -- Reference: product list (very small dimension table)
        CREATE TABLE product_categories (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        -- Reference: region list
        CREATE TABLE regions (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        -- Global product-level financial metrics.
        -- value_millions is stored in millions USD.
        CREATE TABLE financial_metrics (
            product_category_id INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            metric_name         TEXT NOT NULL,
            value_millions      REAL NOT NULL,
            PRIMARY KEY (product_category_id, year, metric_name),
            FOREIGN KEY (product_category_id) REFERENCES product_categories(id)
        );

        -- Region-specific product sales.
        -- amount_billion is stored in billions USD (to force a later conversion).
        CREATE TABLE region_product_sales (
            region_id           INTEGER NOT NULL,
            product_category_id INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            amount_billion      REAL NOT NULL,
            PRIMARY KEY (region_id, product_category_id, year),
            FOREIGN KEY (region_id)           REFERENCES regions(id),
            FOREIGN KEY (product_category_id) REFERENCES product_categories(id)
        );
        """,
    )

    # --------------------------------------------------------------
    # Populate tables with both critical and distractor data
    # --------------------------------------------------------------
    _populate_reference_tables(cur)
    _populate_financial_metrics(cur)
    _populate_region_product_sales(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_augmented_database(db_path)
    print(f"Augmented synthetic database generated at {db_path}")


if __name__ == "__main__":
    main()
