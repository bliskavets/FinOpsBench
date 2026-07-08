import argparse
import sqlite3
import random
from datetime import date

"""
Synthetic DB Generator – AUGMENTED VERSION
=========================================
This script builds a **much richer** SQLite database that still contains the
information required to answer the question:
    "What was the percent of the total assets acquired allocated to undeveloped land?"

Compared with the basic generator, this version introduces additional tables,
columns and extra (distractor) data so that an agent must navigate a more
complex schema.  Nevertheless, the *true* information path (via the Mark Winkler
Portfolio → total assets acquired & undeveloped land allocation) remains
intact.

Schema (v2)
-----------
1. acquisitions
   - acq_id           INTEGER PRIMARY KEY
   - acq_name         TEXT NOT NULL
   - acq_date         TEXT NOT NULL                -- ISO-8601 date

2. financial_metrics  – assorted high-level numbers that belong to an acquisition
   - metric_id        INTEGER PRIMARY KEY
   - acq_id           INTEGER NOT NULL             -- FK → acquisitions(acq_id)
   - metric_name      TEXT NOT NULL                -- e.g. "total assets acquired"
   - metric_value     REAL NOT NULL                -- stored in thousands USD

3. asset_categories   – normalized list of asset categories
   - cat_id           INTEGER PRIMARY KEY
   - cat_name         TEXT NOT NULL UNIQUE         -- e.g. "undeveloped land"
   - parent_cat_id    INTEGER                      -- optional FK → asset_categories(cat_id)

4. asset_allocations  – mapping (acq, category) → amount
   - alloc_id         INTEGER PRIMARY KEY
   - acq_id           INTEGER NOT NULL             -- FK → acquisitions(acq_id)
   - cat_id           INTEGER NOT NULL             -- FK → asset_categories(cat_id)
   - amount           REAL NOT NULL                -- thousands USD

The figure of interest, 154 300 (undeveloped land) and 867 558 (total assets
acquired) for the Mark Winkler portfolio, are faithfully stored.
Several *other* acquisitions with misleading numbers are added to increase
complexity.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def iso(d: date) -> str:
    """Return date as ISO-8601 string."""
    return d.isoformat()


def build_database(db_path: str):
    random.seed(42)  # deterministic distractor data

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Make sure every run starts from a clean state
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS asset_allocations;
        DROP TABLE IF EXISTS asset_categories;
        DROP TABLE IF EXISTS financial_metrics;
        DROP TABLE IF EXISTS acquisitions;
        PRAGMA foreign_keys = ON;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            acq_id     INTEGER PRIMARY KEY,
            acq_name   TEXT NOT NULL,
            acq_date   TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            metric_id     INTEGER PRIMARY KEY,
            acq_id        INTEGER NOT NULL,
            metric_name   TEXT NOT NULL,
            metric_value  REAL NOT NULL,
            FOREIGN KEY (acq_id) REFERENCES acquisitions(acq_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_categories (
            cat_id         INTEGER PRIMARY KEY,
            cat_name       TEXT NOT NULL UNIQUE,
            parent_cat_id  INTEGER,
            FOREIGN KEY (parent_cat_id) REFERENCES asset_categories(cat_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_allocations (
            alloc_id  INTEGER PRIMARY KEY,
            acq_id    INTEGER NOT NULL,
            cat_id    INTEGER NOT NULL,
            amount    REAL NOT NULL,
            FOREIGN KEY (acq_id) REFERENCES acquisitions(acq_id),
            FOREIGN KEY (cat_id) REFERENCES asset_categories(cat_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate asset_categories (master list)
    # ------------------------------------------------------------------
    categories = [
        "operating rental properties",
        "undeveloped land",
        "other assets",
        "lease related intangible assets",
        "goodwill",
        "container storage facility",
        "medical office buildings",
        "industrial warehouses",
        "parking structures",
        "data centres",
    ]

    cat_id_map = {}
    for cat_name in categories:
        cur.execute(
            "INSERT OR IGNORE INTO asset_categories (cat_name) VALUES (?);", (cat_name,)
        )
        cat_id_map[cat_name] = cur.lastrowid if cur.lastrowid else cur.execute(
            "SELECT cat_id FROM asset_categories WHERE cat_name = ?;", (cat_name,)
        ).fetchone()[0]

    # ------------------------------------------------------------------
    # Helper to create a random acquisition with distractor values
    # ------------------------------------------------------------------
    def add_fake_acquisition(acq_name: str, acq_date: date):
        cur.execute(
            "INSERT INTO acquisitions (acq_name, acq_date) VALUES (?, ?);",
            (acq_name, iso(acq_date)),
        )
        acq_id = cur.lastrowid

        # Generate a fake total_assets between 400k and 1.2M
        total_assets = random.randint(400_000, 1_200_000)
        cur.execute(
            "INSERT INTO financial_metrics (acq_id, metric_name, metric_value) VALUES (?, ?, ?);",
            (acq_id, "total assets acquired", total_assets),
        )

        # Allocate amounts across 3–6 random categories (sum intentionally does NOT need to match total assets)
        cats_sample = random.sample(categories, random.randint(3, 6))
        for cat in cats_sample:
            amt = random.randint(10_000, 300_000)
            cur.execute(
                "INSERT INTO asset_allocations (acq_id, cat_id, amount) VALUES (?, ?, ?);",
                (acq_id, cat_id_map[cat], amt),
            )

    # ------------------------------------------------------------------
    # Insert distractor acquisitions first
    # ------------------------------------------------------------------
    fake_acqs = [
        ("Bremner Healthcare Real Estate", date(2007, 2, 15)),
        ("Savannah Industrial Portfolio", date(2006, 9, 1)),
        ("Houston Land & Storage Bundle", date(2008, 7, 21)),
        ("Midwest Office Complex", date(2007, 12, 3)),
    ]
    for name, d in fake_acqs:
        add_fake_acquisition(name, d)

    # ------------------------------------------------------------------
    # Insert the TRUE acquisition – Mark Winkler Portfolio
    # ------------------------------------------------------------------
    cur.execute(
        "INSERT INTO acquisitions (acq_id, acq_name, acq_date) VALUES (?, ?, ?);",
        (999, "Mark Winkler Portfolio", iso(date(2006, 2, 10))),
    )
    mw_acq_id = 999

    # Financial metric: total assets acquired
    cur.execute(
        "INSERT INTO financial_metrics (acq_id, metric_name, metric_value) VALUES (?, ?, ?);",
        (mw_acq_id, "total assets acquired", 867_558),
    )

    # Asset allocations – the important one plus the rest
    allocations = [
        ("operating rental properties", 602_011),
        ("undeveloped land",           154_300),  # ← the key amount
        ("other assets",                10_478),
        ("lease related intangible assets", 86_047),
        ("goodwill",                   14_722),
    ]
    for cat_name, amt in allocations:
        cur.execute(
            "INSERT INTO asset_allocations (acq_id, cat_id, amount) VALUES (?, ?, ?);",
            (mw_acq_id, cat_id_map[cat_name], amt),
        )

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at {db_path}")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
