import argparse
import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Synthetic Database (augmented version)
# --------------------------------------
# The goal of this augmented database is to hold the same core information that
# is required to answer the evaluation question *and* introduce additional
# tables / rows that are irrelevant for the target task so that the environment
# becomes noisier and multi-hop.  
#
# Schema (high level):
#   1. liability_categories        – dimension table (1 row per category)
#   2. liability_entries           – fact table (year, category → amount)
#   3. liability_totals            – optional pre-calculated annual totals
#   4. quarterly_liability_entries – completely irrelevant for the task (noise)
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop existing objects so the script can be re-run idempotently
    cur.execute("DROP TABLE IF EXISTS quarterly_liability_entries")
    cur.execute("DROP TABLE IF EXISTS liability_entries")
    cur.execute("DROP TABLE IF EXISTS liability_totals")
    cur.execute("DROP TABLE IF EXISTS liability_categories")

    # Dimension table holding the canonical category names
    cur.execute(
        """
        CREATE TABLE liability_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        )
        """
    )

    # Fact table with one row per (year, category)
    cur.execute(
        """
        CREATE TABLE liability_entries (
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (category_id) REFERENCES liability_categories(category_id)
        )
        """
    )

    # Optional table that stores the *pre-calculated* totals published by the
    # company.  The correct solution could either use this table or re-sum the
    # granular rows.  We will deliberately *not* rely on it in the reference
    # solver so that more than one path to the answer exists.
    cur.execute(
        """
        CREATE TABLE liability_totals (
            year         INTEGER PRIMARY KEY,
            total_amount REAL NOT NULL
        )
        """
    )

    # Completely irrelevant table that contains quarter-level data, 100 % noise
    # for the evaluated task but useful as a distraction for large language
    # model agents.
    cur.execute(
        """
        CREATE TABLE quarterly_liability_entries (
            year        INTEGER NOT NULL,
            quarter     TEXT    NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (year, quarter, category_id),
            FOREIGN KEY (category_id) REFERENCES liability_categories(category_id)
        )
        """
    )

    conn.commit()


def insert_dimension_data(conn: sqlite3.Connection) -> None:
    """Insert the canonical set of liability category names."""

    categories: List[str] = [
        "income taxes recovered through rates",
        "removal costs recovered through rates",
        "pension and other postretirement benefit balancing accounts",
        "other",
        # a few *irrelevant* categories to increase noise in the DB
        "environmental remediation accounts",
        "low income programs balancing account",
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO liability_categories (name) VALUES (?)",
        [(c,) for c in categories],
    )
    conn.commit()


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    row = cur.execute(
        "SELECT category_id FROM liability_categories WHERE LOWER(name) = LOWER(?)",
        (name,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Category '{name}' not found in dimension table.")
    return row[0]


def insert_fact_data(conn: sqlite3.Connection) -> None:
    """Populate *liability_entries*, *liability_totals* and the noisy quarterly table."""

    cur = conn.cursor()

    # Helper lambda to fetch IDs quickly inside this function
    get_id = lambda n: _get_category_id(cur, n)

    # -----------------------------
    # 1) liability_entries (annual)
    # -----------------------------
    rows_liability_entries: List[Tuple[int, int, float]] = [
        # 2017 granular rows (critical for the evaluation)
        (2017, get_id("income taxes recovered through rates"), 1242),
        (2017, get_id("removal costs recovered through rates"), 315),
        (2017, get_id("pension and other postretirement benefit balancing accounts"), 48),
        (2017, get_id("other"), 59),
        # Noise categories / same year (do NOT influence totals)
        (2017, get_id("environmental remediation accounts"), 12),
        (2017, get_id("low income programs balancing account"), 7),

        # 2016 rows (not needed for the specific query, but good noise)
        (2016, get_id("income taxes recovered through rates"), 2014),
        (2016, get_id("removal costs recovered through rates"), 316),
        (2016, get_id("pension and other postretirement benefit balancing accounts"), 55),
        (2016, get_id("other"), 32),
        (2016, get_id("environmental remediation accounts"), 14),
        (2016, get_id("low income programs balancing account"), 5),
    ]

    cur.executemany(
        "INSERT INTO liability_entries (year, category_id, amount) VALUES (?,?,?)",
        rows_liability_entries,
    )

    # --------------------------------------------
    # 2) liability_totals (pre-calculated, optional)
    # --------------------------------------------
    rows_totals: List[Tuple[int, float]] = [
        (2017, 1664),  # ← used for correct answer (though reference solver re-calculates)
        (2016, 403),
    ]
    cur.executemany(
        "INSERT INTO liability_totals (year, total_amount) VALUES (?, ?)",
        rows_totals,
    )

    # -------------------------------------------
    # 3) quarterly_liability_entries – full noise
    # -------------------------------------------
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    noise_rows: List[Tuple[int, str, int, float]] = []
    for yr in (2016, 2017):
        for q in quarters:
            # Populate only environmental remediation accounts for noise
            noise_rows.append((yr, q, get_id("environmental remediation accounts"), 3.0))
    cur.executemany(
        "INSERT INTO quarterly_liability_entries (year, quarter, category_id, amount) VALUES (?,?,?,?)",
        noise_rows,
    )

    conn.commit()


def build_database(db_path: str) -> None:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_dimension_data(conn)
        insert_fact_data(conn)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite DB file.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"[augmented] Synthetic finance database successfully created at '{args.output}'.")


if __name__ == "__main__":
    main()
