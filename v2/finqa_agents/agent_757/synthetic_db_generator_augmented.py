#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py
-------------------------------------------------------------------
This "augmented" generator creates a substantially richer SQLite
schema than the minimal one produced by *synthetic_db_generator.py*.
Its purpose is to make the information-retrieval path longer and more
confusing for an autonomous agent, while keeping the ground-truth
answer (net purchase of common shares for 2018) derivable through a
chain of tool calls.

Key modelling decisions:
1.  We now store individual trade events instead of a yearly roll-up.
2.  Trade events reference a *trade_type_lookup* table to avoid the
    agent simply filtering on a literal string.
3.  Additional noise tables/rows are introduced (e.g. preferred share
    activity, share authorisations, daily stock prices).  They are not
    needed to answer the question but add surface area.
4.  Multiple transactions per year are inserted so an agent must SUM
    the rows to obtain the yearly totals.
"""
import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path


# --------------------------- helper utilities --------------------------- #


def _random_date(year: int) -> str:
    """Return an ISO-formatted random date within *year*."""
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    delta_days = (end - start).days
    return (start + timedelta(days=random.randint(0, delta_days))).isoformat()


# --------------------------- core generator --------------------------- #

def create_augmented_database(db_path: Path, seed: int = 42):
    random.seed(seed)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist (idempotency)
    cur.executescript(
        """
        DROP TABLE IF EXISTS trade_events;
        DROP TABLE IF EXISTS trade_type_lookup;
        DROP TABLE IF EXISTS preferred_share_activity;
        DROP TABLE IF EXISTS share_authorisations;
        DROP TABLE IF EXISTS daily_stock_price;
        """
    )

    # 1. Lookup table for the type of share transaction
    cur.execute(
        """
        CREATE TABLE trade_type_lookup (
            type_code TEXT PRIMARY KEY,
            description TEXT NOT NULL
        )
        """
    )

    trade_types = [
        ("PUR", "Open-market purchase of common shares"),
        ("REI", "Re-issue of treasury shares"),
        ("DON", "Donation of shares to charitable foundation"),  # noise
        ("SPL", "Stock split distribution"),  # noise
    ]
    cur.executemany("INSERT INTO trade_type_lookup VALUES (?, ?)", trade_types)

    # 2. Table with *individual* trade events (one row per transaction)
    cur.execute(
        """
        CREATE TABLE trade_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_date TEXT NOT NULL,         -- ISO YYYY-MM-DD
            year INTEGER NOT NULL,
            type_code TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(type_code) REFERENCES trade_type_lookup(type_code)
        )
        """
    )

    # Helper to insert multiple rows that sum to a given total
    def _insert_split_events(year: int, type_code: str, total: float, n_parts: int):
        # create *n_parts* positive floats that sum to *total*
        splits = [round(random.uniform(0.1, 1.0), 2) for _ in range(n_parts - 1)]
        residual = round(total - sum(splits), 2)
        splits.append(residual)
        random.shuffle(splits)
        for amt in splits:
            cur.execute(
                "INSERT INTO trade_events (trade_date, year, type_code, amount_millions) VALUES (?, ?, ?, ?)",
                (_random_date(year), year, type_code, amt),
            )

    # Ground-truth totals drawn from the scenario text
    yearly_truth = {
        2016: {"PUR": 8.2, "REI": 3.1},    # synthetic, adds realism
        2017: {"PUR": 6.6, "REI": 5.5},
        2018: {"PUR": 15.1, "REI": 2.6},
        2019: {"PUR": 9.7, "REI": 4.2},    # additional noise year
    }

    # Insert the events (3-5 splits each to force SUM aggregation)
    for yr, mapping in yearly_truth.items():
        for code, total in mapping.items():
            n_parts = random.randint(3, 5)
            _insert_split_events(yr, code, total, n_parts)
        # Optional: insert some DON / SPL noise rows that *should not* be used
        for _ in range(random.randint(1, 3)):
            cur.execute(
                "INSERT INTO trade_events (trade_date, year, type_code, amount_millions) VALUES (?, ?, 'DON', ?)",
                (_random_date(yr), yr, round(random.uniform(0.2, 1.3), 2)),
            )

    # 3. Irrelevant noise tables
    cur.execute(
        """
        CREATE TABLE preferred_share_activity (
            year INTEGER PRIMARY KEY,
            authorised_millions INTEGER,
            issued_millions INTEGER
        )
        """
    )
    cur.executemany(
        "INSERT INTO preferred_share_activity VALUES (?, ?, ?)",
        [
            (2017, 5.4, 0),
            (2018, 5.4, 0),
        ],
    )

    cur.execute(
        """
        CREATE TABLE share_authorisations (
            auth_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            share_class TEXT,
            authorised_millions REAL
        )
        """
    )
    cur.executemany(
        "INSERT INTO share_authorisations (year, share_class, authorised_millions) VALUES (?, ?, ?)",
        [
            (2018, "COMMON", 37.0),
            (2018, "PREFERRED", 5.4),
            (2017, "COMMON", 36.5),
        ],
    )

    cur.execute(
        """
        CREATE TABLE daily_stock_price (
            price_date TEXT PRIMARY KEY,
            close_price REAL
        )
        """
    )
    # Insert just a handful of dummy rows for noise
    for day in ["2018-01-02", "2018-05-14", "2018-10-29"]:
        cur.execute("INSERT INTO daily_stock_price VALUES (?, ?)", (day, round(random.uniform(50, 75), 2)))

    conn.commit()
    conn.close()


# --------------------------- CLI entry-point --------------------------- #


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_database(db_path)
    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()