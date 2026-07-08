import argparse
import os
import sqlite3
import random
from pathlib import Path

# ---------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# ---------------------------------------------------------------------------
# This script creates a richer SQLite database than the minimal one produced
# in step 2.  The goal is to introduce indirection, noise and additional
# relational structure while still keeping the information required to answer
# the target question fully represented (and *only* implicitly reachable
# through multiple joins).
#
# Schema overview
# ---------------
# 1. months
#       id INTEGER PRIMARY KEY
#       year INTEGER NOT NULL
#       month_num INTEGER NOT NULL   -- 1 = January, ... , 12 = December
#       month_name TEXT NOT NULL
#       quarter INTEGER NOT NULL     -- 1..4
#
# 2. share_repurchase
#       id INTEGER PRIMARY KEY
#       month_id INTEGER NOT NULL REFERENCES months(id)
#       shares_purchased INTEGER NOT NULL
#       average_price   REAL    NOT NULL  -- USD
#
# 3. withheld_shares  (not required for the final answer but can distract)
#       id INTEGER PRIMARY KEY
#       month_id INTEGER NOT NULL REFERENCES months(id)
#       shares_withheld INTEGER NOT NULL
#
# 4. quarterly_totals (contains a *pre-computed* weighted-average price that
#                      the agent *could* use as a shortcut – but only after
#                      figuring out the right quarter key)
#       id INTEGER PRIMARY KEY
#       year INTEGER NOT NULL
#       quarter INTEGER NOT NULL
#       total_shares INTEGER NOT NULL
#       weighted_avg_price REAL NOT NULL  -- USD
# ---------------------------------------------------------------------------

# Source (truth) data for Q4 2015 taken from the problem statement
Q4_2015_MONTHLY = [
    # (month_num, month_name, shares, avg_price, shares_withheld)
    (10, "october",  2_140_511, 20.54, 1_004),
    (11, "november", 1_126_378, 22.95, 1_777),
    (12, "december", 1_881_992, 22.97, 9_342),
]

# For extra noise: generate synthetic data for January–September 2015.
RANDOM_MONTHLY_TEMPLATE = [
    (1, "january"), (2, "february"), (3, "march"),
    (4, "april"), (5, "may"), (6, "june"),
    (7, "july"), (8, "august"), (9, "september"),
]

random.seed(42)  # reproducibility


def build_database(db_path: str):
    # Remove old DB if present (idempotency)
    if Path(db_path).exists():
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ─────────────────────────────────────────────────────────────────────
    # Create schema
    # ─────────────────────────────────────────────────────────────────────

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE months (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            month_num INTEGER NOT NULL,
            month_name TEXT NOT NULL,
            quarter INTEGER NOT NULL
        );

        CREATE TABLE share_repurchase (
            id INTEGER PRIMARY KEY,
            month_id INTEGER NOT NULL REFERENCES months(id),
            shares_purchased INTEGER NOT NULL,
            average_price REAL NOT NULL
        );

        CREATE TABLE withheld_shares (
            id INTEGER PRIMARY KEY,
            month_id INTEGER NOT NULL REFERENCES months(id),
            shares_withheld INTEGER NOT NULL
        );

        CREATE TABLE quarterly_totals (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            total_shares INTEGER NOT NULL,
            weighted_avg_price REAL NOT NULL
        );
        """
    )

    # ─────────────────────────────────────────────────────────────────────
    # Populate months table (2015)
    # ─────────────────────────────────────────────────────────────────────
    month_rows = []
    # Months 1–9 (noise)
    for month_num, month_name in RANDOM_MONTHLY_TEMPLATE:
        quarter = (month_num - 1) // 3 + 1
        month_rows.append((2015, month_num, month_name, quarter))

    # Months 10–12 (truth data present)
    for month_num, month_name, *_ in Q4_2015_MONTHLY:
        quarter = 4
        month_rows.append((2015, month_num, month_name, quarter))

    cur.executemany(
        "INSERT INTO months (year, month_num, month_name, quarter) VALUES (?,?,?,?)",
        month_rows,
    )

    # Map (year, month_num) -> month_id for FK look-ups
    cur.execute("SELECT id, month_num FROM months WHERE year = 2015")
    month_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ─────────────────────────────────────────────────────────────────────
    # Populate share_repurchase & withheld_shares tables
    # ─────────────────────────────────────────────────────────────────────

    share_rows = []
    withheld_rows = []

    # Noise rows for Jan–Sep (random but plausible values)
    for month_num, _ in RANDOM_MONTHLY_TEMPLATE:
        shares = random.randint(500_000, 2_500_000)
        price = round(random.uniform(15.0, 25.0), 2)
        share_rows.append((month_id_map[month_num], shares, price))
        withheld_rows.append((month_id_map[month_num], random.randint(500, 5_000)))

    # Truth rows for Oct–Dec
    for month_num, _name, shares, price, withheld in Q4_2015_MONTHLY:
        share_rows.append((month_id_map[month_num], shares, price))
        withheld_rows.append((month_id_map[month_num], withheld))

    cur.executemany(
        "INSERT INTO share_repurchase (month_id, shares_purchased, average_price) VALUES (?,?,?)",
        share_rows,
    )
    cur.executemany(
        "INSERT INTO withheld_shares (month_id, shares_withheld) VALUES (?,?)",
        withheld_rows,
    )

    # ─────────────────────────────────────────────────────────────────────
    # Compute & insert quarterly total rows (Q1–Q4) for 2015
    # ─────────────────────────────────────────────────────────────────────

    for quarter in range(1, 5):
        cur.execute(
            """
            SELECT sr.shares_purchased, sr.average_price
            FROM share_repurchase sr
            JOIN months m ON m.id = sr.month_id
            WHERE m.year = 2015 AND m.quarter = ?
            """,
            (quarter,),
        )
        rows = cur.fetchall()
        total_shares = sum(r[0] for r in rows)
        # Weighted average price = Σ(shares*price) / Σ(shares)
        if total_shares == 0:
            w_avg_price = 0.0
        else:
            w_avg_price = sum(r[0] * r[1] for r in rows) / total_shares
        w_avg_price = round(w_avg_price, 2)

        cur.execute(
            "INSERT INTO quarterly_totals (year, quarter, total_shares, weighted_avg_price) VALUES (?,?,?,?)",
            (2015, quarter, total_shares, w_avg_price),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
