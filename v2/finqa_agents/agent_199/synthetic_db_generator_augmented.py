import argparse
import os
import random
import sqlite3
from pathlib import Path

# ----------------------------------------------------------------------------
# Helper constants – canonical data that is *actually* needed for the answer.
# ----------------------------------------------------------------------------
TARGET_FISCAL_YEAR = 2011
TRUE_TOTAL_MILLIONS = 11_394.0
TRUE_LT1YR_MILLIONS = 2_278.0

# Granular breakdown taken from the disclosure (in millions)
CATEGORY_BREAKDOWN_2011 = {
    "long-term debt": {
        "total": 9_276.0,
        "<1y": 1_973.0,
        "1-3y": 1_169.0,
        "4-5y": 1_944.0,
        ">5y": 4_190.0,
    },
    "operating leases": {
        "total": 1_129.0,
        "<1y": 237.0,
        "1-3y": 389.0,
        "4-5y": 228.0,
        ">5y": 275.0,
    },
    "capital lease obligations": {
        "total": 989.0,
        "<1y": 68.0,
        "1-3y": 136.0,
        "4-5y": 138.0,
        ">5y": 647.0,
    },
    # The *aggregate* row – this is what eventually gets queried by the agent.
    "total contractual cash obligations": {
        "total": TRUE_TOTAL_MILLIONS,
        "<1y": TRUE_LT1YR_MILLIONS,
        "1-3y": 1_694.0,
        "4-5y": 2_310.0,
        ">5y": 5_112.0,
    },
}

# Extra decoy categories that look plausible but are not relevant to the asked
# question. These will clutter the DB and (hopefully) distract less robust
# reasoning agents.
DECOY_CATEGORIES = [
    "interest-rate swap obligations",
    "derivative margin collateral",
    "pension funding deficit",
    "share-based compensation vesting",
]

# All maturity buckets – keeping the *order* explicit makes later GUI display
# or joins easier.
MATURITY_BUCKETS = [
    ("<1y", 0, 1),    # start, end (exclusive) in years; None = open ended
    ("1-3y", 1, 3),
    ("4-5y", 4, 5),
    (">5y", 5, None),
    ("total", None, None),  # aggregate bucket
]

# ----------------------------------------------------------------------------
# Database creation helpers
# ----------------------------------------------------------------------------

def _ensure_dir(path: Path):
    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)


def create_database(db_path: str):
    """Create a *more complex* SQLite schema containing:
    1. Lookup tables for categories & maturity buckets.
    2. A fact table for fiscal-year obligations (many rows per year).

    Complexity additions vs. the baseline DB:
    • Normalised schema (joins required).
    • Multiple fiscal years (2010-2013) to complicate filtering.
    • Several decoy categories.
    """

    # Ensure repeatability for synthetic numbers
    random.seed(42)

    _ensure_dir(Path(db_path))
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE obligation_category (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        );

        CREATE TABLE maturity_bucket (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            label         TEXT NOT NULL UNIQUE,
            start_years   INTEGER,         -- NULL = open
            end_years     INTEGER,         -- NULL = open (exclusive)
            bucket_order  INTEGER NOT NULL -- to keep ordering stable
        );

        CREATE TABLE fiscal_obligation (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year        INTEGER NOT NULL,
            category_id        INTEGER NOT NULL REFERENCES obligation_category(id),
            maturity_bucket_id INTEGER NOT NULL REFERENCES maturity_bucket(id),
            amount_millions    REAL    NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate lookup tables
    # ---------------------------------------------------------------------
    # Categories (both real + decoys)
    all_categories = list(CATEGORY_BREAKDOWN_2011.keys()) + DECOY_CATEGORIES
    cur.executemany(
        "INSERT INTO obligation_category (name) VALUES (?);",
        [(c,) for c in all_categories],
    )

    # Maturity buckets
    cur.executemany(
        "INSERT INTO maturity_bucket (label, start_years, end_years, bucket_order) VALUES (?, ?, ?, ?);",
        [(*bucket, idx) for idx, bucket in enumerate(MATURITY_BUCKETS)],
    )

    # ---------------------------------------------------------------------
    # Helper look-up dicts (name → id)
    # ---------------------------------------------------------------------
    cur.execute("SELECT id, name FROM obligation_category;")
    category2id = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, label FROM maturity_bucket;")
    bucket2id = {label: bid for bid, label in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Insert *true* 2011 data that is essential for the answer
    # ---------------------------------------------------------------------
    for cat, bucket_dict in CATEGORY_BREAKDOWN_2011.items():
        for bucket_label, amount in bucket_dict.items():
            cur.execute(
                """
                INSERT INTO fiscal_obligation (
                    fiscal_year, category_id, maturity_bucket_id, amount_millions
                ) VALUES (?, ?, ?, ?);
                """,
                (
                    TARGET_FISCAL_YEAR,
                    category2id[cat],
                    bucket2id[bucket_label],
                    amount,
                ),
            )

    # ---------------------------------------------------------------------
    # Insert *decoy* years (2010, 2012, 2013) with random-ish data.
    # These rows serve no purpose for the correct answer but expand search
    # space.
    # ---------------------------------------------------------------------
    other_years = [2010, 2012, 2013]
    for fiscal_year in other_years:
        for cat in all_categories:
            for bucket_label, _, _ in MATURITY_BUCKETS:
                # Generate deterministic pseudo-random numbers within a band.
                base = random.uniform(50.0, 5_000.0)
                # Larger totals for the aggregate row so that it remains > sum of parts.
                if cat == "total contractual cash obligations":
                    base *= 2.5
                amount = round(base, 2)
                cur.execute(
                    "INSERT INTO fiscal_obligation (fiscal_year, category_id, maturity_bucket_id, amount_millions) VALUES (?, ?, ?, ?);",
                    (fiscal_year, category2id[cat], bucket2id[bucket_label], amount),
                )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the augmented SQLite database.",
    )
    args = parser.parse_args()

    create_database(args.output)

    # The script is silent on success – existence of the DB suffices.


if __name__ == "__main__":
    main()