import argparse
import random
import sqlite3
from typing import Dict, List, Tuple

# -------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -------------------------------------------------------------
# This script builds a *richer* synthetic SQLite database that models the
# contractual-obligation schedule described in the scenario.  The schema is
# intentionally more granular than the minimal version so that an agent needs
# to perform several hops in order to obtain the required numbers.
#
# 1. obligations            – master data for every obligation (one row / item)
# 2. repayment_buckets      – one row per obligation & time bucket
# 3. market_data (noise)    – unrelated information that can distract an agent
# -------------------------------------------------------------

BUCKETS = [
    "LT1Y",     # < 1 year
    "Y1_3",     # 1-3 years
    "Y3_5",     # 3-5 years
    "GT5Y",     # > 5 years
]

# Helper ---------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys=ON;

        CREATE TABLE IF NOT EXISTS obligations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            category    TEXT NOT NULL,
            total_amt   INTEGER NOT NULL            -- in thousands USD
        );

        CREATE TABLE IF NOT EXISTS repayment_buckets (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_id   INTEGER NOT NULL REFERENCES obligations(id) ON DELETE CASCADE,
            bucket_label    TEXT NOT NULL,          -- e.g. LT1Y, Y1_3 …
            amount          INTEGER NOT NULL        -- in thousands USD
        );

        /* A completely unrelated table to make the DB look more realistic */
        CREATE TABLE IF NOT EXISTS market_data (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of    TEXT NOT NULL,
            sentiment_index REAL NOT NULL
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data for the obligations that are relevant to the question (exact amounts
# taken from the scenario).  Additional "noise" obligations are appended later.
# ---------------------------------------------------------------------------

def _core_obligations_data() -> List[Tuple[str, str, int, Dict[str, int]]]:
    """Return a list of tuples with obligation master & bucket schedule."""

    return [
        # name,           category, total, bucket-dict
        (
            "long-term debt",
            "debt",
            6424582,
            {
                "LT1Y": 619373,
                "Y1_3": 1248463,
                "Y3_5": 3002931,
                "GT5Y": 1553815,
            },
        ),
        (
            "operating leases",
            "lease",
            131791,
            {
                "LT1Y": 15204,
                "Y1_3": 28973,
                "Y3_5": 26504,
                "GT5Y": 61110,
            },
        ),
        (
            "ship construction contracts",
            "capex",
            6138219,
            {
                "LT1Y": 1016892,
                "Y1_3": 1363215,
                "Y3_5": 1141212,
                "GT5Y": 2616900,
            },
        ),
        (
            "port facilities",
            "lease",
            138308,
            {
                "LT1Y": 30509,
                "Y1_3": 43388,
                "Y3_5": 23316,
                "GT5Y": 41095,
            },
        ),
        (
            "interest",
            "interest",
            947967,
            {
                "LT1Y": 218150,
                "Y1_3": 376566,
                "Y3_5": 203099,
                "GT5Y": 150152,
            },
        ),
        (
            "other",
            "other",
            168678,
            {
                "LT1Y": 54800,
                "Y1_3": 73653,
                "Y3_5": 23870,
                "GT5Y": 16355,
            },
        ),
    ]


def _generate_noise_obligations() -> List[Tuple[str, str, int, Dict[str, int]]]:
    """Craft several extra obligations whose figures are irrelevant."""
    noise = []
    random.seed(42)
    for name, cat in [
        ("derivative liabilities", "derivative"),
        ("environmental commitments", "capex"),
        ("future pension payments", "pension"),
    ]:
        total = random.randint(100000, 900000)
        # Split total randomly across buckets ensuring the sum matches
        remaining = total
        buckets = {}
        for i, b in enumerate(BUCKETS):
            if i == len(BUCKETS) - 1:
                buckets[b] = remaining
            else:
                amt = random.randint(0, remaining)
                buckets[b] = amt
                remaining -= amt
        noise.append((name, cat, total, buckets))
    return noise


def _populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    all_obligations = _core_obligations_data() + _generate_noise_obligations()

    for name, cat, total, bucket_dict in all_obligations:
        cur.execute(
            "INSERT INTO obligations (name, category, total_amt) VALUES (?,?,?)",
            (name, cat, total),
        )
        obligation_id = cur.lastrowid

        for bucket_label, amount in bucket_dict.items():
            cur.execute(
                """
                INSERT INTO repayment_buckets (obligation_id, bucket_label, amount)
                VALUES (?,?,?)
                """,
                (obligation_id, bucket_label, amount),
            )

    # Insert a couple of rows of market data (pure noise)
    for date, sentiment in [("2017-12-31", 0.34), ("2018-03-31", -0.12)]:
        cur.execute(
            "INSERT INTO market_data (as_of, sentiment_index) VALUES (?,?)",
            (date, sentiment),
        )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB file",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
