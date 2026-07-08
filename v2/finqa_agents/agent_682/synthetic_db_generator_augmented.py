import argparse
import sqlite3
from pathlib import Path
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer SQLite database than the base environment so that the agent
must navigate through multiple tables – and ignore many irrelevant ones – to
answer the question:
    "What portion of the final purchase price is related to developed
    technology for the Biolucent acquisition?"

The previous version of this script had a bug caused by a mismatched number of
SQL placeholders when inserting rows for *other* (noise) acquisitions.  That
issue is fixed here by explicitly building the random ISO‐8601 dates in Python
and passing them as bound parameters, so the SQL uses **exactly** four `?`
place-holders and we supply four values.

Schema (summary)
================
acquisitions         – one row per acquisition target
categories           – lookup table for allocation line-items
acquisition_items    – allocation rows for each acquisition (FKs to the above)

synergy_estimates, pro_forma_adjustments, earnout_schedules – distractor tables
that are **not** required to compute the correct answer but exist to mislead
naïve agents.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _exec(conn: sqlite3.Connection, sql: str, params=()):
    """Thin wrapper around `cursor.execute` that returns the cursor."""
    cur = conn.cursor()
    cur.execute(sql, params)
    return cur


def build_augmented_db(db_path: Path) -> None:
    """Build the augmented finance database at *db_path* (overwrite if exists)."""

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)

    # Turn on FK enforcement (off by default in SQLite)
    _exec(conn, "PRAGMA foreign_keys = ON;")

    ###########################################################################
    # Core tables                                                             #
    ###########################################################################
    _exec(
        conn,
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            target_name TEXT NOT NULL,
            announcement_date TEXT NOT NULL,   -- ISO-8601 date string
            final_purchase_price REAL NOT NULL -- in thousands USD
        );
        """,
    )

    _exec(
        conn,
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            category_type TEXT NOT NULL
        );
        """,
    )

    _exec(
        conn,
        """
        CREATE TABLE acquisition_items (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id)    REFERENCES categories(id)    ON DELETE CASCADE
        );
        """,
    )

    ###########################################################################
    # Distractor / noise tables                                               #
    ###########################################################################
    _exec(
        conn,
        """
        CREATE TABLE synergy_estimates (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER,
            description TEXT,
            npv REAL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """,
    )

    _exec(
        conn,
        """
        CREATE TABLE pro_forma_adjustments (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER,
            adjustment_name TEXT,
            amount REAL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """,
    )

    _exec(
        conn,
        """
        CREATE TABLE earnout_schedules (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER,
            max_payout REAL,
            hurdle_description TEXT,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """,
    )

    ###########################################################################
    # Populate lookup table `categories`                                      #
    ###########################################################################
    category_rows = [
        (1, "net tangible assets acquired", "tangible"),
        (2, "developed technology and know how", "intangible"),
        (3, "customer relationship", "intangible"),
        (4, "trade name", "intangible"),
        (5, "deferred income tax liabilities net", "tax"),
        (6, "goodwill", "goodwill"),
    ]

    _exec(conn, "INSERT INTO categories (id, name, category_type) VALUES (?, ?, ?);", category_rows[0])
    for row in category_rows[1:]:
        _exec(conn, "INSERT INTO categories (id, name, category_type) VALUES (?, ?, ?);", row)

    ###########################################################################
    # Insert core acquisition: Biolucent                                      #
    ###########################################################################
    _exec(
        conn,
        "INSERT INTO acquisitions (id, target_name, announcement_date, final_purchase_price) VALUES (?, ?, ?, ?);",
        (1, "Biolucent", "2007-09-18", 73200.0),
    )

    biolucent_items = [
        # (category_id, amount)
        (1, 2800.0),   # net tangible assets
        (2, 12300.0),  # developed technology
        (3, 17000.0),  # customer relationship
        (4, 2800.0),   # trade name
        (5, -9500.0),  # deferred tax liability
        (6, 47800.0),  # goodwill
    ]

    for idx, (cat_id, amt) in enumerate(biolucent_items, start=1):
        _exec(
            conn,
            "INSERT INTO acquisition_items (id, acquisition_id, category_id, amount) VALUES (?, ?, ?, ?);",
            (idx, 1, cat_id, amt),
        )

    ###########################################################################
    # Insert *other* acquisitions with noisy data                             #
    ###########################################################################
    other_acq_names = ["EndoVision", "NeoCardia", "Photonix", "GeneQuest"]
    cat_ids = [row[0] for row in category_rows]

    acquisition_item_id = len(biolucent_items) + 1  # continue IDs
    next_acq_id = 2

    for name in other_acq_names:
        # Randomised but deterministic enough for testing
        final_pp = random.choice([54000.0, 120000.0, 88500.0, 64000.0])
        days_ago = random.randint(100, 2000)
        announcement_date = (date.today() - timedelta(days=days_ago)).isoformat()

        _exec(
            conn,
            "INSERT INTO acquisitions (id, target_name, announcement_date, final_purchase_price) VALUES (?, ?, ?, ?);",
            (next_acq_id, name, announcement_date, final_pp),
        )

        # Populate random allocation rows (noise only)
        for _ in range(random.randint(3, 6)):
            cat_id = random.choice(cat_ids)
            amount = round(random.uniform(-10000.0, 50000.0), 2)
            _exec(
                conn,
                "INSERT INTO acquisition_items (id, acquisition_id, category_id, amount) VALUES (?, ?, ?, ?);",
                (acquisition_item_id, next_acq_id, cat_id, amount),
            )
            acquisition_item_id += 1

        next_acq_id += 1

    ###########################################################################
    # Populate distractor tables                                              #
    ###########################################################################
    _exec(
        conn,
        "INSERT INTO synergy_estimates (acquisition_id, description, npv) VALUES (1, 'Cross-selling opportunities', 15000.0);",
    )

    _exec(
        conn,
        "INSERT INTO earnout_schedules (acquisition_id, max_payout, hurdle_description) VALUES (1, 15000.0, 'Revenue targets FY2010/FY2011');",
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (with distractors).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
