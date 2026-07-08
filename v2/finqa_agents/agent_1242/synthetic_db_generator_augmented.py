import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
==================================
A *harder* version of the synthetic finance database.  The goal of the augmented
schema is to insert additional, potentially distracting, information and split
previously-single tables into several related tables so that the retrieval path
for the correct answer becomes longer.

Key design choices for augmentation:
1.  Buckets are normalised into their own table (`payment_buckets`) and are
    referenced by surrogate integer primary-keys elsewhere – therefore an agent
    first has to translate a textual bucket (e.g. "2017") into an ID before it
    can obtain the monetary amount.
2.  Minimum sponsorship payments are now stored in `sponsorship_payments` with
    a `payment_type` column.  We insert *both* the "minimum" type (relevant)
    and some irrelevant rows such as "incentive" and/or other payment types.
3.  A new `contracts` table is added that lists a variety of fictional
    endorsement contracts.  These are never required for solving the task but
    add noise to the database.
4.  The grand total remains accessible via the `totals` table but it is now
    labelled with a specific key: `minimum_sponsorship_payments_total`.  Other
    totals (e.g., incentive totals) are inserted to act as decoys.

Despite the additional complexity, *all* numbers relevant to computing the
answer (35.9 %) remain exactly the same as in the minimal database created in
`synthetic_db_generator.py` – they are simply stored differently.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_tables(cur: sqlite3.Cursor) -> None:
    """Create the normalised schema."""
    cur.executescript(
        """
        CREATE TABLE payment_buckets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bucket TEXT NOT NULL UNIQUE              -- e.g. "2017", "2022 and thereafter"
        );

        CREATE TABLE sponsorship_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bucket_id INTEGER NOT NULL,
            payment_type TEXT NOT NULL,              -- e.g. "minimum", "incentive"
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (bucket_id) REFERENCES payment_buckets(id)
        );

        CREATE TABLE totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            total_key TEXT NOT NULL UNIQUE,          -- e.g. "minimum_sponsorship_payments_total"
            amount_thousands INTEGER NOT NULL
        );

        -- Irrelevant but noisy table
        CREATE TABLE contracts (
            contract_id INTEGER PRIMARY KEY AUTOINCREMENT,
            athlete_name TEXT NOT NULL,
            sport TEXT NOT NULL,
            start_year INTEGER NOT NULL,
            end_year INTEGER NOT NULL,
            guaranteed_fee_thousands INTEGER NOT NULL
        );
        """
    )


def insert_core_data(cur: sqlite3.Cursor) -> None:
    """Populate the tables with both relevant and distracting data."""
    # --- 1. Insert bucket dimension -----------------------------------------
    buckets_ordered = [
        "2017",
        "2018",
        "2019",
        "2020",
        "2021",
        "2022 and thereafter",
    ]
    cur.executemany(
        "INSERT INTO payment_buckets (bucket) VALUES (?)",
        [(b,) for b in buckets_ordered],
    )

    # Helper map bucket -> id for later inserts
    bucket_id_of = {
        bucket: cur.execute(
            "SELECT id FROM payment_buckets WHERE bucket = ?", (bucket,)
        ).fetchone()[0]
        for bucket in buckets_ordered
    }

    # --- 2. Insert *minimum* sponsorship payments (relevant rows) -----------
    min_amounts = {
        "2017": 176_138,
        "2018": 166_961,
        "2019": 142_987,
        "2020": 124_856,
        "2021": 118_168,
        "2022 and thereafter": 626_495,
    }
    cur.executemany(
        """
        INSERT INTO sponsorship_payments (bucket_id, payment_type, amount_thousands)
        VALUES (?, 'minimum', ?)
        """,
        [
            (bucket_id_of[bucket], amt) for bucket, amt in min_amounts.items()
        ],
    )

    # --- 3. Insert *incentive* rows (irrelevant) ----------------------------
    for bucket in buckets_ordered:
        rand_amt = random.randint(1_000, 5_000)  # small random distraction
        cur.execute(
            "INSERT INTO sponsorship_payments (bucket_id, payment_type, amount_thousands)"
            " VALUES (?, 'incentive', ?)",
            (bucket_id_of[bucket], rand_amt),
        )

    # --- 4. Insert totals ----------------------------------------------------
    # Relevant grand total (minimum sponsorship payments)
    cur.execute(
        "INSERT INTO totals (total_key, amount_thousands)"
        " VALUES ('minimum_sponsorship_payments_total', ?)",
        (1_355_605,),
    )

    # Irrelevant totals (decoys)
    cur.execute(
        "INSERT INTO totals (total_key, amount_thousands)"
        " VALUES ('incentive_sponsorship_payments_total', ?)",
        (cur.execute(
            "SELECT SUM(amount_thousands) FROM sponsorship_payments WHERE payment_type = 'incentive'"
        ).fetchone()[0],),
    )

    # --- 5. Insert noisy contract data --------------------------------------
    fake_athletes = [
        ("Alex Pro", "Basketball"),
        ("Jordan Swift", "Running"),
        ("Casey Goal", "Soccer"),
        ("Riley Ace", "Tennis"),
    ]
    for name, sport in fake_athletes:
        start = random.choice(range(2015, 2021))
        end = start + random.choice(range(2, 6))
        fee = random.randint(10_000, 120_000)
        cur.execute(
            "INSERT INTO contracts (athlete_name, sport, start_year, end_year, guaranteed_fee_thousands)"
            " VALUES (?, ?, ?, ?, ?)",
            (name, sport, start, end, fee),
        )


def build_database(db_path: str) -> None:
    """Create the augmented SQLite database at `db_path`."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    insert_core_data(cur)

    conn.commit()
    conn.close()


###############################################################################
# Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
