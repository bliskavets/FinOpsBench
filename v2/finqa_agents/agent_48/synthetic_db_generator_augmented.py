import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
This *augmented* DB generator builds on top of the minimal schema that existed in
`synthetic_db_generator.py`.

Goals of the augmentation:
1.  Introduce an additional level of indirection (subsidiaries) so that the
    yearly amounts relevant to the answer have to be **aggregated** over more
    than one row.
2.  Introduce *distractor* obligation categories and subsidiaries whose data are
    **irrelevant** to the final answer but can potentially mis-lead an agent.
3.  Keep the true numeric answer (mathematical range for 2013-2017) **unchanged
    (36.7)** yet reachable via a multi-hop, multi-table path.

Schema created by this file (SQLite):

1. categories(
       id INTEGER PK,
       name TEXT UNIQUE NOT NULL,
       group_name TEXT NOT NULL    -- purely decorative / distractor
   )

2. subsidiaries(
       id INTEGER PK,
       name TEXT UNIQUE NOT NULL
   )

3. subsidiary_obligations(
       id INTEGER PK,
       category_id INTEGER NOT NULL REFERENCES categories(id),
       subsidiary_id INTEGER NOT NULL REFERENCES subsidiaries(id),
       year INTEGER NOT NULL,
       amount REAL NOT NULL        -- stored in *millions*
   )

The data for the *target* category – "Redeemable Noncontrolling Interests & Call
Options w/ Affiliates" – are split across **two** subsidiaries so that an agent
has to *sum* amounts before computing the range.  Additional noise categories
and subsidiaries are inserted as decoys.
"""

TARGET_CATEGORY = "Redeemable Noncontrolling Interests & Call Options w/ Affiliates"
NOISE_CATEGORIES = [
    "Deferred Acquisition Payments",
    "Total Contingent Acquisition Payments",
    "Cash Compensation Expense (Noise)",
    "Legal Provisions (Noise)"
]

SUBSIDIARIES = ["Alpha Holdings", "Beta Ventures", "Gamma Retail", "Delta Ops"]

# Yearly *totals* for the target category (taken from the logic of the initial
# environment – they correspond to the deferred-payments row and yield a range
# of 36.7).
TARGET_TOTALS = {
    2013: 26.0,
    2014: 12.4,
    2015: 9.7,
    2016: 46.4,
    2017: 18.9,
}


def _split_amount(total: float) -> Tuple[float, float]:
    """Deterministically split *total* into two parts that sum back to it."""
    # We pick a 60-40 split that is reproducible (no RNG).
    part1 = round(total * 0.6, 1)
    part2 = round(total - part1, 1)
    # Make sure rounding error did not break the equality.
    assert abs(part1 + part2 - total) < 1e-6, "Split does not sum to total"
    return part1, part2


def _insert_target_category(cur: sqlite3.Cursor, category_id: int):
    """Insert subsidiary-level rows for the *target* category."""
    # We will use S1 = Alpha Holdings (idx 0) and S2 = Beta Ventures (idx 1)
    alpha_id, beta_id = 1, 2  # Because we know how we insert subsidiaries later

    for yr, ttl in TARGET_TOTALS.items():
        a_amt, b_amt = _split_amount(ttl)
        cur.execute(
            """
            INSERT INTO subsidiary_obligations
                   (category_id, subsidiary_id, year, amount)
            VALUES (?, ?, ?, ?);
            """,
            (category_id, alpha_id, yr, a_amt),
        )
        cur.execute(
            """
            INSERT INTO subsidiary_obligations
                   (category_id, subsidiary_id, year, amount)
            VALUES (?, ?, ?, ?);
            """,
            (category_id, beta_id, yr, b_amt),
        )


def _insert_noise_data(cur: sqlite3.Cursor, cat_id_start: int, sub_id_start: int):
    """Insert irrelevant categories, subsidiaries and lots of useless rows."""
    # Add two extra subsidiaries that will own random noise obligations.
    extra_subs = [
        ("Gamma Retail",),
        ("Delta Ops",),
    ]
    cur.executemany("INSERT OR IGNORE INTO subsidiaries(name) VALUES (?);", extra_subs)

    # For each noise category, add one row per year and subsidiary with random
    # *small* amounts.
    rng = random.Random(42)  # deterministic noise
    for cat_name in NOISE_CATEGORIES:
        cur.execute(
            "INSERT INTO categories(name, group_name) VALUES (?, ?);",
            (cat_name, "Noise Group"),
        )
        cat_id = cur.lastrowid
        for sub_id in range(1, len(SUBSIDIARIES) + 1):
            for yr in range(2013, 2018):
                noise_amt = round(rng.uniform(0.1, 5.0), 1)
                cur.execute(
                    """
                    INSERT INTO subsidiary_obligations
                           (category_id, subsidiary_id, year, amount)
                    VALUES (?, ?, ?, ?);
                    """,
                    (cat_id, sub_id, yr, noise_amt),
                )


def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables if any (makes the generator idempotent for local runs).
    cur.executescript(
        """
        DROP TABLE IF EXISTS subsidiary_obligations;
        DROP TABLE IF EXISTS subsidiaries;
        DROP TABLE IF EXISTS categories;
        """
    )

    # Create fresh schema.
    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            group_name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE subsidiaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE subsidiary_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            subsidiary_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(category_id)  REFERENCES categories(id),
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        );
        """
    )

    # Insert subsidiaries first – the order is important for deterministic IDs.
    cur.executemany(
        "INSERT INTO subsidiaries(name) VALUES (?);",
        [(name,) for name in SUBSIDIARIES],
    )

    # Insert target category.
    cur.execute(
        "INSERT INTO categories(name, group_name) VALUES (?, ?);",
        (TARGET_CATEGORY, "Contingent Acquisition"),
    )
    target_cat_id = cur.lastrowid
    _insert_target_category(cur, target_cat_id)

    # Insert noise.
    _insert_noise_data(cur, target_cat_id + 1, len(SUBSIDIARIES) + 1)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created/re-created.",
    )
    args = parser.parse_args()
    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
