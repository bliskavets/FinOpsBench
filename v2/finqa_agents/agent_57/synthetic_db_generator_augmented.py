import argparse
import random
import sqlite3
from typing import List, Tuple

"""
Fixed version – synthetic_db_generator_augmented.py
--------------------------------------------------
The previous revision failed with:
    sqlite3.IntegrityError: NOT NULL constraint failed: payment_buckets.bucket_sequence
because `_get_id()` inserted a new row into `payment_buckets` providing only the
`label` column whereas both `bucket_sequence` and `short_term_flag` were defined
as `NOT NULL` *without* default values.  The quick, resilient fix is to supply
sane defaults at the DDL level so every INSERT that omits these columns still
succeeds.  We choose → bucket_sequence = 0, short_term_flag = 0.

No other logic changes are required – the subsequent `UPDATE` performed in
`_insert_buckets()` will overwrite the default values with the intended ones.
"""

###############################################################################
#                                SCHEMA DESIGN                               #
###############################################################################


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # ---- FIX: provide DEFAULT values so minimal INSERT works --------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_buckets (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            label           TEXT UNIQUE NOT NULL,
            bucket_sequence INTEGER NOT NULL DEFAULT 0,
            short_term_flag INTEGER NOT NULL DEFAULT 0 CHECK (short_term_flag IN (0,1))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payment_obligations (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_period_id INTEGER NOT NULL,
            lease_type_id       INTEGER NOT NULL,
            bucket_id           INTEGER NOT NULL,
            amount              REAL    NOT NULL,
            FOREIGN KEY (reporting_period_id) REFERENCES reporting_periods(id),
            FOREIGN KEY (lease_type_id)       REFERENCES lease_types(id),
            FOREIGN KEY (bucket_id)           REFERENCES payment_buckets(id)
        );
        """
    )

    # Noise / distraction tables --------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS subsidiaries (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            region TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS claims_liabilities (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_id       INTEGER,
            description         TEXT,
            estimated_range_low  REAL,
            estimated_range_high REAL,
            FOREIGN KEY (subsidiary_id) REFERENCES subsidiaries(id)
        );
        """
    )

    conn.commit()

###############################################################################
#                            DATA POPULATION LOGIC                           #
###############################################################################

# Core business data (truthful numbers for 2016) -----------------------------
OPERATING_BUCKETS_2016: List[Tuple[str, int, float]] = [
    ("2017", 1, 461),
    ("2018", 2, 390),
    ("2019", 3, 348),
    ("2020", 4, 285),
    ("2021", 5, 245),
    ("Later Years", 6, 1314),
]
OPERATING_TOTAL_2016 = sum(row[2] for row in OPERATING_BUCKETS_2016)

CAPITAL_BUCKETS_2016: List[Tuple[str, int, float]] = [
    ("2017", 1, 221),
    ("2018", 2, 193),
    ("2019", 3, 179),
    ("2020", 4, 187),
    ("2021", 5, 158),
    ("Later Years", 6, 417),
]
CAPITAL_TOTAL_2016 = sum(row[2] for row in CAPITAL_BUCKETS_2016)


# Helper functions -----------------------------------------------------------

def _get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    """Return *id* for value in column, inserting a minimal row if necessary."""
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?)", (value,))
    return cur.lastrowid


def _insert_buckets(cur: sqlite3.Cursor) -> None:
    labels = [
        ("2016", 0, 1),
        ("2017", 1, 1),  # short-term bucket
        ("2018", 2, 0),
        ("2019", 3, 0),
        ("2020", 4, 0),
        ("2021", 5, 0),
        ("Later Years", 6, 0),
        ("Total", 99, 0),
    ]
    for label, seq, st_flag in labels:
        _ = _get_id(cur, "payment_buckets", "label", label)
        cur.execute(
            """
            UPDATE payment_buckets
               SET bucket_sequence = ?, short_term_flag = ?
             WHERE label = ?
            """,
            (seq, st_flag, label),
        )


def populate_core_lease_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension look-ups / inserts ------------------------------------------
    operating_id = _get_id(cur, "lease_types", "name", "operating")
    capital_id = _get_id(cur, "lease_types", "name", "capital")

    reporting_2016_id = _get_id(cur, "reporting_periods", "fiscal_year", 2016)

    _insert_buckets(cur)

    # Helper – map bucket label → id
    def bucket_id(label: str) -> int:
        cur.execute("SELECT id FROM payment_buckets WHERE label = ?", (label,))
        return cur.fetchone()[0]

    # Operating lease obligations for 2016 ----------------------------------
    for label, _seq, amount in OPERATING_BUCKETS_2016:
        cur.execute(
            """
            INSERT INTO lease_payment_obligations
                  (reporting_period_id, lease_type_id, bucket_id, amount)
            VALUES (?,?,?,?)
            """,
            (reporting_2016_id, operating_id, bucket_id(label), amount),
        )

    cur.execute(
        """
        INSERT INTO lease_payment_obligations
              (reporting_period_id, lease_type_id, bucket_id, amount)
        VALUES (?,?,?,?)
        """,
        (reporting_2016_id, operating_id, bucket_id("Total"), OPERATING_TOTAL_2016),
    )

    # Capital lease obligations for 2016 ------------------------------------
    for label, _seq, amount in CAPITAL_BUCKETS_2016:
        cur.execute(
            """
            INSERT INTO lease_payment_obligations
                  (reporting_period_id, lease_type_id, bucket_id, amount)
            VALUES (?,?,?,?)
            """,
            (reporting_2016_id, capital_id, bucket_id(label), amount),
        )
    cur.execute(
        """INSERT INTO lease_payment_obligations
                  (reporting_period_id, lease_type_id, bucket_id, amount)
            VALUES (?,?,?,?)""",
        (reporting_2016_id, capital_id, bucket_id("Total"), CAPITAL_TOTAL_2016),
    )

    conn.commit()

###############################################################################
#                           NOISE / DISTRACTION DATA                         #
###############################################################################

def _random_amount() -> float:
    return round(random.uniform(50, 1500), 2)


def populate_noise(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Subsidiaries -----------------------------------------------------------
    subs = [
        ("Alpha Rail Services", "US"),
        ("Beta Cargo", "EU"),
        ("Gamma Logistics", "APAC"),
    ]
    cur.executemany("INSERT INTO subsidiaries (name, region) VALUES (?, ?)", subs)

    subs_ids = [row[0] for row in cur.execute("SELECT id FROM subsidiaries").fetchall()]
    for sub_id in subs_ids:
        for _ in range(random.randint(1, 3)):
            cur.execute(
                """
                INSERT INTO claims_liabilities
                      (subsidiary_id, description, estimated_range_low, estimated_range_high)
                VALUES (?,?,?,?)
                """,
                (
                    sub_id,
                    "Personal injury claim",
                    _random_amount(),
                    _random_amount() + 200,
                ),
            )

    # Extraneous lease data for additional fiscal years ---------------------
    lease_type_ids = {
        name: _get_id(cur, "lease_types", "name", name) for name in ("operating", "capital")
    }

    payment_bucket_ids = {
        label: _get_id(cur, "payment_buckets", "label", label)
        for label in ("2017", "2018", "2019", "2020", "2021", "Later Years", "Total")
    }

    for year in (2014, 2015, 2017, 2018, 2019, 2020):
        rp_id = _get_id(cur, "reporting_periods", "fiscal_year", year)
        for lease_name, lease_id in lease_type_ids.items():
            total = 0.0
            for label in ("2017", "2018", "2019", "2020", "2021", "Later Years"):
                amt = _random_amount()
                total += amt
                cur.execute(
                    """
                    INSERT INTO lease_payment_obligations
                          (reporting_period_id, lease_type_id, bucket_id, amount)
                    VALUES (?,?,?,?,?)
                    """,
                    (rp_id, lease_id, payment_bucket_ids[label], amt),
                )
            cur.execute(
                """
                INSERT INTO lease_payment_obligations
                      (reporting_period_id, lease_type_id, bucket_id, amount)
                VALUES (?,?,?,?,?)
                """,
                (rp_id, lease_id, payment_bucket_ids["Total"], total),
            )

    conn.commit()

###############################################################################
#                                      CLI                                   #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB (lease payments + noise)"
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the sqlite DB file to create"
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_lease_data(conn)
        populate_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
