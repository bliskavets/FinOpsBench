import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented synthetic database generator
====================================
Compared with the baseline generator, this script builds a more realistic schema that
splits the information across multiple related tables and also adds distracting data
that is not required to answer the target question.  Only a subset of rows correspond
to the "minimum" sponsorship/marketing commitments that matter for the calculation.
Other rows (e.g. commitment_type = "bonus" or unrelated marketing categories) are
inserted deliberately to force multi-hop reasoning by an agent that will later query
this database through higher-level tools.
"""

# ---------------------------------------------------------------------------
# Helper data structures
# ---------------------------------------------------------------------------

# Core data used to answer the question (commitment_type == "minimum").
CORE_MINIMUM_PAYMENTS: List[Tuple[str, int]] = [
    ("2017", 176_138),
    ("2018", 166_961),
    ("2019", 142_987),
    ("2020", 124_856),
    ("2021", 118_168),
    ("2022 and thereafter", 626_495),
]

TOTAL_MINIMUM_PAYMENTS = 1_355_605  # Provided in scenario

# Distractor data – does not affect the correct answer
DISTRACTOR_PAYMENTS: List[Tuple[str, str, int]] = [
    ("2017", "bonus", 12_000),
    ("2018", "bonus", 10_500),
    ("2019", "royalty", 7_250),
    ("2020", "product_supply", 4_100),
    ("2021", "royalty", 6_600),
    ("2022 and thereafter", "bonus", 55_000),
    ("All years", "indemnification_cap", 0),  # Zero-amount example
]

# Additional irrelevant marketing categories to make schema larger
MARKETING_CATEGORIES = [
    ("brand_ambassador"),
    ("event_sponsorship"),
    ("digital_campaign"),
]


# ---------------------------------------------------------------------------
# DB creation routines
# ---------------------------------------------------------------------------

def create_schema(cursor: sqlite3.Cursor):
    """Creates the augmented schema with several related tables."""

    # Drop existing tables for a clean slate
    cursor.execute("DROP TABLE IF EXISTS years;")
    cursor.execute("DROP TABLE IF EXISTS marketing_categories;")
    cursor.execute("DROP TABLE IF EXISTS sponsorship_commitments;")
    cursor.execute("DROP TABLE IF EXISTS summary_totals;")

    # years table: one row per label (e.g. "2017", "2022 and thereafter")
    cursor.execute(
        """
        CREATE TABLE years (
            year_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT UNIQUE NOT NULL
        );
        """
    )

    # marketing_categories table: irrelevant extra table
    cursor.execute(
        """
        CREATE TABLE marketing_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # sponsorship_commitments: each row is a commitment for a particular year.
    # commitment_type distinguishes between "minimum" (core) and other types.
    cursor.execute(
        """
        CREATE TABLE sponsorship_commitments (
            commitment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id       INTEGER NOT NULL,
            commitment_type TEXT NOT NULL,  -- e.g. minimum, bonus, royalty, etc.
            amount          INTEGER NOT NULL,  -- stored in whole US dollars
            FOREIGN KEY(year_id) REFERENCES years(year_id)
        );
        """
    )

    # summary_totals table: holds pre-computed totals for certain commitment_types.
    cursor.execute(
        """
        CREATE TABLE summary_totals (
            summary_id INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type TEXT NOT NULL,
            total_amount    INTEGER NOT NULL
        );
        """
    )


def populate_years(cursor: sqlite3.Cursor):
    """Insert distinct year labels into the years table and return a mapping."""
    year_labels = sorted({label for label, _ in CORE_MINIMUM_PAYMENTS} | {row[0] for row in DISTRACTOR_PAYMENTS})

    cursor.executemany(
        "INSERT INTO years (year_label) VALUES (?);",
        [(lbl,) for lbl in year_labels],
    )

    # Build mapping from label -> year_id
    cursor.execute("SELECT year_id, year_label FROM years;")
    return {row[1]: row[0] for row in cursor.fetchall()}


def populate_marketing_categories(cursor: sqlite3.Cursor):
    cursor.executemany(
        "INSERT INTO marketing_categories (category_name) VALUES (?);",
        [(name,) for name in MARKETING_CATEGORIES],
    )


def populate_sponsorship_commitments(cursor: sqlite3.Cursor, year_map):
    """Insert both core and distractor commitments."""
    # Core minimum commitments
    minimum_rows = [
        (year_map[label], "minimum", amount) for label, amount in CORE_MINIMUM_PAYMENTS
    ]
    # Distractors
    distractor_rows = [
        (year_map[label], c_type, amount) for label, c_type, amount in DISTRACTOR_PAYMENTS
    ]
    cursor.executemany(
        "INSERT INTO sponsorship_commitments (year_id, commitment_type, amount) VALUES (?,?,?);",
        minimum_rows + distractor_rows,
    )


def populate_summary_totals(cursor: sqlite3.Cursor):
    """Insert the pre-computed total for minimum commitments only."""
    cursor.execute(
        "INSERT INTO summary_totals (commitment_type, total_amount) VALUES (?, ?);",
        ("minimum", TOTAL_MINIMUM_PAYMENTS),
    )


def create_augmented_db(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    year_id_map = populate_years(cur)
    populate_marketing_categories(cur)
    populate_sponsorship_commitments(cur, year_id_map)
    populate_summary_totals(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB written to {args.output}")


if __name__ == "__main__":
    main()
