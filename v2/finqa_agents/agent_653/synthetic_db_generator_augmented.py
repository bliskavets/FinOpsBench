import argparse
import sqlite3
from pathlib import Path
import random

"""Synthetic database generator (augmented / harder version)
----------------------------------------------------------------
We extend the very small schema that existed in the basic environment to a
multi-table design with extra (irrelevant) noise rows so that an agent has to
navigate a longer reasoning chain and ignore distractions.

Schema (v2)
===========
share_classes
    id              INTEGER  PK
    class_series    TEXT     -- human readable share-class name
    company_name    TEXT

share_counts
    class_id        INTEGER  FK -> share_classes(id)
    fiscal_year     INTEGER
    shares_outstanding INTEGER -- absolute number of shares, *noise* for this task

#  ✓ TABLE USED BY CORRECT PLAN
#  We intentionally break the dividend figure (billions of USD) out into its
#  own summary table keyed by share class + fiscal year.
dividends_summary
    id              INTEGER PK
    class_id        INTEGER FK -> share_classes(id)
    fiscal_year     INTEGER
    dividend_billions REAL     -- **amount already expressed in *billions* USD**

#  Extra noisy tables to increase difficulty
corporate_actions
    id              INTEGER PK
    class_id        INTEGER FK
    action_date     TEXT
    action_type     TEXT       -- e.g. "split", "buyback", etc.
    amount          REAL       -- meaning depends on action_type (noise)

currency_fx
    currency_code   TEXT PK
    usd_rate        REAL       -- conversion into USD (irrelevant)
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # share_classes
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_classes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            class_series    TEXT    NOT NULL,
            company_name    TEXT    NOT NULL
        );
        """
    )

    # share_counts  (not used for the answer but good distracting info)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_counts (
            class_id            INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            shares_outstanding  INTEGER NOT NULL,
            FOREIGN KEY(class_id) REFERENCES share_classes(id)
        );
        """
    )

    # dividends_summary – *USED* by tools
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends_summary (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id            INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            dividend_billions   REAL    NOT NULL,
            FOREIGN KEY(class_id) REFERENCES share_classes(id)
        );
        """
    )

    # extra noise tables ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS corporate_actions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id        INTEGER NOT NULL,
            action_date     TEXT    NOT NULL,
            action_type     TEXT    NOT NULL,
            amount          REAL,
            FOREIGN KEY(class_id) REFERENCES share_classes(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_fx (
            currency_code TEXT PRIMARY KEY,
            usd_rate      REAL NOT NULL
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Insert share classes for Visa Inc. as well as a few irrelevant ones.
    # ---------------------------------------------------------------------
    visa_classes = [
        "Class A",  # noise
        "Class C Series I",  # noise
        "Class C Series II",  # relevant ✅
        "Class C Series III",  # relevant ✅
    ]

    other_company_classes = [
        "Preferred Series B",  # noise
        "Common Stock",  # noise
    ]

    class_id_map = {}

    for cls in visa_classes:
        cur.execute(
            "INSERT INTO share_classes (class_series, company_name) VALUES (?, ?);",
            (cls, "Visa Inc."),
        )
        class_id_map[cls] = cur.lastrowid

    for cls in other_company_classes:
        cur.execute(
            "INSERT INTO share_classes (class_series, company_name) VALUES (?, ?);",
            (cls, "RandomCorp"),
        )
        class_id_map[cls] = cur.lastrowid

    # ------------------------------------------------------------------
    # Insert a bunch of share count rows (pure noise for this particular
    # question).  We use random-ish values just to bulk up the DB.
    # ------------------------------------------------------------------
    for cls, cid in class_id_map.items():
        for yr in (2006, 2007, 2008, 2009):
            shares = random.randint(5_000_000, 400_000_000)
            cur.execute(
                "INSERT INTO share_counts (class_id, fiscal_year, shares_outstanding) VALUES (?,?,?);",
                (cid, yr, shares),
            )

    # ------------------------------------------------------------------
    # The *essential* data: dividend payments for year 2008 in *billions* USD
    # Visa Class-C Series II & III share the total 0.105 billion equally.
    # ------------------------------------------------------------------
    essential_rows = [
        (class_id_map["Class C Series II"], 2008, 0.0525),
        (class_id_map["Class C Series III"], 2008, 0.0525),
    ]
    cur.executemany(
        "INSERT INTO dividends_summary (class_id, fiscal_year, dividend_billions) VALUES (?,?,?);",
        essential_rows,
    )

    # some irrelevant dividend rows (noise)
    noise_rows = [
        (class_id_map["Class A"], 2008, 0.20),
        (class_id_map["Preferred Series B"], 2020, 1.5),
    ]
    cur.executemany(
        "INSERT INTO dividends_summary (class_id, fiscal_year, dividend_billions) VALUES (?,?,?);",
        noise_rows,
    )

    # ------------------------------------------------------------------
    # Seed other noisy tables just so they exist
    # ------------------------------------------------------------------
    action_types = ["split", "buyback", "issuance"]
    for cid in class_id_map.values():
        for _ in range(3):
            cur.execute(
                "INSERT INTO corporate_actions (class_id, action_date, action_type, amount) VALUES (?,?,?,?);",
                (
                    cid,
                    f"200{random.randint(6,9)}-0{random.randint(1,9)}-15",
                    random.choice(action_types),
                    random.random() * 5,
                ),
            )

    # FX rates table (noise)
    fx_rows = [
        ("USD", 1.0),
        ("EUR", 1.1),
        ("JPY", 0.0091),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currency_fx (currency_code, usd_rate) VALUES (?,?);",
        fx_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written",
    )
    args = parser.parse_args()

    # make sure destination directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
