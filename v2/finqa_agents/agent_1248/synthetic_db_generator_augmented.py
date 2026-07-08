import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Augmented synthetic database generator
# -----------------------------------------------------------------------------
# The goal of this augmented version is to make the storage layer noticeably
# more complex while **still** keeping the information necessary to answer the
# question present and reachable (albeit in more hops).
#
# Design decisions for additional complexity:
#   1. Split the "long-term borrowing" figures across several normalized tables
#      (reports, metrics, borrowing_data).
#   2. Introduce multiple reports per year (consolidated vs subsidiary) so an
#      agent must pick the correct consolidated data.
#   3. Add extra, irrelevant metrics and random noise rows that could mislead an
#      unsophisticated strategy that scans for first match.
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # reports – one row per financial report of a legal entity for a year
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE reports (
            id              INTEGER PRIMARY KEY,
            year            INTEGER NOT NULL,
            entity          TEXT NOT NULL,
            is_consolidated INTEGER NOT NULL CHECK (is_consolidated IN (0, 1))
        );
        """
    )

    # ---------------------------------------------------------------
    # metrics – dictionary of metric names we will store numerically
    # ---------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # borrowing_data – the fact table with (report, metric) → numeric value
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE borrowing_data (
            report_id   INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id),
            UNIQUE (report_id, metric_id)
        );
        """
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Data insertion helpers
# -----------------------------------------------------------------------------


def insert_dictionary_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    metrics = [
        (1, "weighted_avg_coupon"),
        (2, "effective_avg_after_swaps"),
        # Decoys
        (3, "average_duration"),
        (4, "weighted_avg_coupon_local_currency"),
        (5, "effective_avg_before_swaps"),
    ]
    cur.executemany("INSERT INTO metrics (id, name) VALUES (?, ?);", metrics)

    reports: List[Tuple[int, int, str, int]] = [
        # Consolidated – the ones we actually need
        (1, 2011, "Morgan Stanley", 1),
        (2, 2012, "Morgan Stanley", 1),
        (3, 2013, "Morgan Stanley", 1),
        # Subsidiary / non-consolidated – noise
        (4, 2011, "Subsidiary X", 0),
        (5, 2012, "Subsidiary X", 0),
        (6, 2013, "Subsidiary X", 0),
    ]
    cur.executemany(
        "INSERT INTO reports (id, year, entity, is_consolidated) VALUES (?, ?, ?, ?);",
        reports,
    )
    conn.commit()


# -----------------------------------------------------------------------------
# Insert the numerical values – both the ground-truth ones (for consolidated
# reports) and distracting noise for the subsidiaries / other metrics.
# -----------------------------------------------------------------------------


def insert_borrowing_numbers(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Ground-truth consolidated values required to answer the question.
    truth_rows = [
        # (report_id, metric_id, value)
        (1, 1, 4.0),  # 2011 coupon
        (1, 2, 1.9),  # 2011 effective after swaps
        (2, 1, 4.4),  # 2012 coupon
        (2, 2, 2.3),  # 2012 effective after swaps
        (3, 1, 4.4),  # 2013 coupon
        (3, 2, 2.2),  # 2013 effective after swaps
    ]

    # Generate some decoy rows for subsidiaries and irrelevant metrics so that
    # there is more clutter in the DB.
    decoy_rows: List[Tuple[int, int, float]] = []
    random.seed(42)
    for report_id in [4, 5, 6]:  # subsidiary reports
        for metric_id in [1, 2, 3, 4, 5]:
            # Random values in a plausible range but NOT equal to the ground-truth
            value = round(random.uniform(1.0, 7.0), 2)
            decoy_rows.append((report_id, metric_id, value))

    # Add some extra irrelevant metrics for the consolidated reports as well
    for report_id in [1, 2, 3]:
        for metric_id in [3, 4, 5]:
            value = round(random.uniform(1.0, 7.0), 2)
            decoy_rows.append((report_id, metric_id, value))

    # Bulk insert everything
    cur.executemany(
        "INSERT INTO borrowing_data (report_id, metric_id, value) VALUES (?, ?, ?);",
        truth_rows + decoy_rows,
    )
    conn.commit()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------


def create_database(db_path: str):
    """Create the augmented synthetic SQLite database."""
    # If file exists – remove it so we always start from a clean slate.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)
        insert_dictionary_tables(conn)
        insert_borrowing_numbers(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# CLI wrapper – invoked by the evaluation harness
# -----------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
