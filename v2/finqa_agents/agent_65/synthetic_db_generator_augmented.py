import argparse
import os
import random
import sqlite3
from typing import List, Tuple


# ------------------------------
# Synthetic *augmented* DB maker
# ------------------------------
# The idea is to create a richer schema so that tool-builders (and later an
# agent) must navigate a couple of indirections instead of pulling two plain
# numbers from a single table.  We therefore split the original single table
# into:
#   1. firm_metrics          – firm-wide metrics (e.g. consolidated NII)
#   2. business_units        – lookup table holding business unit names
#   3. annual_metrics        – BU-specific metrics (e.g. NII for CIB Markets)
# We additionally populate the DB with several *irrelevant* rows to increase
# the search space/noise.
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create tables for the augmented schema."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS firm_metrics;
        DROP TABLE IF EXISTS business_units;
        DROP TABLE IF EXISTS annual_metrics;

        CREATE TABLE business_units (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );

        /* Firm-wide metrics (no business unit context) */
        CREATE TABLE firm_metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL,
            metric  TEXT NOT NULL,
            value   REAL NOT NULL,
            UNIQUE(year, metric)
        );

        /* Metrics that are *specific* to a given BU (e.g. NII for CIB) */
        CREATE TABLE annual_metrics (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            year             INTEGER NOT NULL,
            business_unit_id INTEGER NOT NULL,
            metric           TEXT NOT NULL,
            value            REAL NOT NULL,
            FOREIGN KEY (business_unit_id) REFERENCES business_units(id),
            UNIQUE(year, business_unit_id, metric)
        );
        """
    )


def _insert_business_units(cur: sqlite3.Cursor) -> None:
    bu_names = [
        "Corporate",
        "CIB Markets",
        "Commercial Banking",
        "Asset & Wealth Management",
        "Consumer & Community Banking",
    ]
    cur.executemany("INSERT INTO business_units (name) VALUES (?);", [(name,) for name in bu_names])


def _get_bu_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM business_units WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Business unit '{name}' not found – DB population bug")
    return int(row[0])


def _populate_firm_metrics(cur: sqlite3.Cursor) -> None:
    # Ground-truth numbers that matter for the target question (NII managed)
    key_rows: List[Tuple[int, str, float]] = [
        (2014, "net_interest_income_managed", 44619.0),
        (2015, "net_interest_income_managed", 44620.0),
        (2016, "net_interest_income_managed", 47292.0),
    ]

    # Add some noise – other firm-level metrics the agent *doesn't* need
    random.seed(42)
    extra_metrics = [
        "total_assets",
        "total_liabilities",
        "net_revenue",
        "overhead_ratio",
    ]
    for year in (2014, 2015, 2016):
        for m in extra_metrics:
            key_rows.append((year, m, round(random.uniform(50_000, 2_000_000), 2)))

    cur.executemany(
        "INSERT INTO firm_metrics (year, metric, value) VALUES (?, ?, ?);", key_rows
    )


def _populate_annual_metrics(cur: sqlite3.Cursor) -> None:
    """Populate BU-specific metrics, including the *essential* CIB Markets NII."""
    # First, BU IDs
    cib_id = _get_bu_id(cur, "CIB Markets")

    # Essential rows for CIB Markets NII (part of the final computation)
    rows: List[Tuple[int, int, str, float]] = [
        (2014, cib_id, "net_interest_income", 6032.0),
        (2015, cib_id, "net_interest_income", 5298.0),
        (2016, cib_id, "net_interest_income", 6334.0),
    ]

    # Now add distractor rows for other BUs & other metrics
    random.seed(7)
    other_bus = [
        _get_bu_id(cur, "Corporate"),
        _get_bu_id(cur, "Commercial Banking"),
        _get_bu_id(cur, "Asset & Wealth Management"),
        _get_bu_id(cur, "Consumer & Community Banking"),
    ]
    other_metrics = ["net_interest_income", "fee_income", "non_interest_expense"]

    for year in (2014, 2015, 2016):
        for bu_id in other_bus:
            for metric in other_metrics:
                # Keep numbers reasonably sized but meaningless for us
                value = round(random.uniform(1_000, 25_000), 2)
                rows.append((year, bu_id, metric, value))

    cur.executemany(
        "INSERT INTO annual_metrics (year, business_unit_id, metric, value) VALUES (?, ?, ?, ?);",
        rows,
    )


# --------------- Entry-point ----------------

def create_augmented_db(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_business_units(cur)
    _populate_firm_metrics(cur)
    _populate_annual_metrics(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB ")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite database file name (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB written to {args.output}")