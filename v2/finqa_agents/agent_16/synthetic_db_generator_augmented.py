import argparse
import os
import random
import re
import sqlite3
from typing import List, Tuple, Optional

"""
This *augmented* DB generator builds on top of the simple version but adds
extra relational structure and a fair bit of “distractor” data so that an
agent needs to navigate across several tables (company → obligation → total)
 to arrive at the final answer.

Schema
------
companies(id PK, name)
obligations(id PK, company_id FK → companies.id, name, category)
amounts(id PK, obligation_id FK → obligations.id, period, amount)

All monetary figures are expressed in **thousands of US-dollars** to stay
consistent with the source disclosure.
"""

# ----------------------------------------------------------------------------
#  Source numbers for the *Skyworks* 2011 disclosure (in thousands)
# ----------------------------------------------------------------------------
SKYWORKS_OBLIGATIONS: List[Tuple[str, int, int, int, int, int]] = [
    ("short-term debt obligations", 26677, 26677, 2014, 2014, 2014),
    ("cash premium on convertible notes due march 2012 ( 1 )", 23558, 23558, 2014, 2014, 2014),
    ("other commitments ( 2 )", 5170, 3398, 1772, 2014, 2014),
    ("operating lease obligations", 37788, 8247, 13819, 9780, 5942),
    ("contingent consideration for business combinations ( 3 )", 59400, 58400, 1000, 2014, 2014),
    ("other long-term liabilities ( 4 )", 34199, 2683, 769, 146, 30601),
    ("total ( 5 )", 186792, 122963, 17360, 9926, 36543),
]

PERIOD_LABELS = (
    "total",
    "less than 1 year",
    "1–3 years",
    "3–5 years",
    "thereafter",
)

# ----------------------------------------------------------------------------
#  Convenience helpers
# ----------------------------------------------------------------------------

def _clean_int(val: int | str) -> int:
    if isinstance(val, int):
        return val
    cleaned = re.sub(r"[\$,]", "", str(val)).strip()
    return int(cleaned) if cleaned else 0


def _insert_many(cur: sqlite3.Cursor, sql: str, rows: List[tuple]):
    cur.executemany(sql, rows)


# ----------------------------------------------------------------------------
#  Core DB creation logic
# ----------------------------------------------------------------------------

def create_db(db_path: str = "synthetic_finance.db") -> None:
    """Create / overwrite the SQLite DB with the augmented schema and data."""

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1️⃣  Schema definition
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE obligations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL REFERENCES companies(id),
            name        TEXT NOT NULL,
            category    TEXT
        );

        CREATE TABLE amounts (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_id   INTEGER NOT NULL REFERENCES obligations(id),
            period          TEXT NOT NULL,           -- e.g. 'total', '1–3 years'
            amount          INTEGER NOT NULL         -- in *thousands* of USD
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2️⃣  Populate *target* company – Skyworks
    # ---------------------------------------------------------------------
    cur.execute("INSERT INTO companies(name) VALUES(?)", ("Skyworks Solutions",))
    skyworks_id = cur.lastrowid

    for row in SKYWORKS_OBLIGATIONS:
        name, *amnts = row
        cur.execute(
            "INSERT INTO obligations(company_id, name, category) VALUES(?,?,?)",
            (skyworks_id, name.lower(), "disclosed")
        )
        obl_id = cur.lastrowid
        # map the 5 numbers to the 5 period labels
        for period, amt in zip(PERIOD_LABELS, amnts):
            cur.execute(
                "INSERT INTO amounts(obligation_id, period, amount) VALUES(?,?,?)",
                (obl_id, period, _clean_int(amt))
            )

    # ---------------------------------------------------------------------
    # 3️⃣  Add *distractor* companies with randomised data to complicate search
    # ---------------------------------------------------------------------
    rng = random.Random(42)
    fake_companies = [
        "Acme Semi", "Globex Corp.", "Initech", "Soylent Systems", "Umbrella Holdings"
    ]
    fake_obligations = [
        "equipment lease commitments",
        "research funding agreements",
        "building lease obligations",
        "convertible notes payable",
        "vendor purchase commitments",
    ]

    for comp in fake_companies:
        cur.execute("INSERT INTO companies(name) VALUES(?)", (comp,))
        comp_id = cur.lastrowid
        for _ in range(rng.randint(3, 7)):
            ob_name = rng.choice(fake_obligations)
            cur.execute(
                "INSERT INTO obligations(company_id, name, category) VALUES(?,?,?)",
                (comp_id, ob_name.lower(), "fake")
            )
            ob_id = cur.lastrowid
            # fabricate amounts (in thousands)
            total = rng.randint(5_000, 120_000)
            splits = [
                int(total * rng.uniform(0.2, 0.5)),   # <1y
                int(total * rng.uniform(0.1, 0.3)),   # 1–3y
                int(total * rng.uniform(0.05, 0.2)),  # 3–5y
            ]
            remainder = total - sum(splits)
            period_amounts = [total, *splits, remainder]
            for period, amt in zip(PERIOD_LABELS, period_amounts):
                cur.execute(
                    "INSERT INTO amounts(obligation_id, period, amount) VALUES(?,?,?)",
                    (ob_id, period, amt)
                )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
#  CLI entry-point (kept minimal so the harness can invoke this script)
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path for the SQLite DB file")
    parser.add_argument("--db_path", default=None, help="Alias for --output (backward compatibility)")
    args = parser.parse_args()

    target = args.db_path or args.output
    create_db(target)


if __name__ == "__main__":
    main()
