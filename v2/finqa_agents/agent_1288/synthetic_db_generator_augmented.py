import argparse
import os
import random
import sqlite3
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py  (Step 5)
================================================
This *augmented* version of the database generator creates a richer schema
than the minimal one used in the basic environment.  Extra tables and rows
(“noise”) are introduced so that an agent must select the correct path among
several distractors.  Nevertheless, the information required to answer the
question

    "What portion of the IPO net proceeds was used for redemptions of class B
     and class C (series I) common stock on March 2008?"

is still present and *reachable* – albeit via a longer trail of joins / look-ups
that the upcoming tools (tools_augmented.py) will expose.

Schema overview
---------------
1. ipo
   • ipo_id                INTEGER  PRIMARY KEY
   • company               TEXT
   • ipo_date              TEXT      -- YYYY-MM-DD
   • net_proceeds_billion  REAL      -- +ve number

2. redemptions
   • redemption_id         INTEGER  PRIMARY KEY
   • ipo_id                INTEGER  NOT NULL  REFERENCES ipo(ipo_id)
   • share_class           TEXT                -- e.g. "B", "C"
   • series                TEXT                -- e.g. "I", "II", "III"
   • redemption_date       TEXT
   • shares_redeemed       INTEGER
   • redemption_price      REAL      -- USD per share
   • cash_outflow_billion  REAL      -- ‑ve number

3. escrow_funding          (irrelevant but realistic)
4. conversions             (irrelevant but realistic)
5. misc_transactions       (pure noise – unrelated cash flows)

Populated data
--------------
• ipo row for Visa on 2008-03-18 with net proceeds +19.1 B.
• redemptions rows:
    – 2008-03-20 class B & class C-I  cash_outflow_billion −13.4 B
    – 2008-10-15 class C-II & C-III  cash_outflow_billion −2.7 B
  (We split the latter into two separate rows to add ambiguity.)
• Several additional random misc_transactions to mislead naïve agents.

The answer (70.2 %) is therefore encoded implicitly as
    abs(−13.4) / 19.1 ≈ 0.702 → 70.2 %
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _remove_existing(path: str):
    if os.path.exists(path):
        os.remove(path)


def _random_date(start: date, end: date) -> str:
    """Return a random ISO date string between *start* and *end*."""
    delta_days = (end - start).days
    return (start + timedelta(days=random.randint(0, delta_days))).isoformat()


# ---------------------------------------------------------------------------
# DB Builder
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    _remove_existing(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE ipo (
            ipo_id               INTEGER PRIMARY KEY,
            company              TEXT    NOT NULL,
            ipo_date             TEXT    NOT NULL,
            net_proceeds_billion REAL    NOT NULL
        );

        CREATE TABLE redemptions (
            redemption_id        INTEGER PRIMARY KEY,
            ipo_id               INTEGER NOT NULL REFERENCES ipo(ipo_id),
            share_class          TEXT    NOT NULL,
            series               TEXT,
            redemption_date      TEXT    NOT NULL,
            shares_redeemed      INTEGER,
            redemption_price     REAL,
            cash_outflow_billion REAL    NOT NULL
        );

        CREATE TABLE escrow_funding (
            id                   INTEGER PRIMARY KEY,
            ipo_id               INTEGER NOT NULL REFERENCES ipo(ipo_id),
            funding_date         TEXT    NOT NULL,
            amount_billion       REAL    NOT NULL
        );

        CREATE TABLE conversions (
            id                   INTEGER PRIMARY KEY,
            ipo_id               INTEGER NOT NULL REFERENCES ipo(ipo_id),
            from_class           TEXT,
            to_class             TEXT,
            conversion_rate      REAL,
            conversion_date      TEXT
        );

        CREATE TABLE misc_transactions (
            id                   INTEGER PRIMARY KEY,
            txn_date             TEXT NOT NULL,
            description          TEXT,
            amount_billion       REAL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate core data
    # ------------------------------------------------------------------
    # 1. IPO row
    cur.execute(
        "INSERT INTO ipo (ipo_id, company, ipo_date, net_proceeds_billion) VALUES (?,?,?,?)",
        (1, "Visa Inc.", "2008-03-18", 19.1),
    )

    # 2. Redemptions rows
    redemptions = [
        # Primary redemption in scope of the question
        (
            1,  # redemption_id
            1,  # ipo_id FK
            "B",  # share_class
            None,  # series
            "2008-03-20",  # redemption_date
            154_738_487,  # shares
            42.77,  # USD/share
            -13.4,  # cash outflow in billions USD
        ),
        # Same March 2008 redemption – class C (series I)
        (
            2,
            1,
            "C",
            "I",
            "2008-03-20",
            159_657_751,
            42.77,
            0.0,  # 0 here because we treat total cash in the B row; add realism but irrelevant.
        ),
        # October 2008 redemptions (distractors)
        (
            3,
            1,
            "C",
            "II",
            "2008-10-15",
            0,
            0.0,
            -1.146,  # billions
        ),
        (
            4,
            1,
            "C",
            "III",
            "2008-10-15",
            35_263_585,
            42.77,
            -1.508,  # billions
        ),
    ]
    cur.executemany(
        """
        INSERT INTO redemptions (
            redemption_id, ipo_id, share_class, series, redemption_date,
            shares_redeemed, redemption_price, cash_outflow_billion
        ) VALUES (?,?,?,?,?,?,?,?)
        """,
        redemptions,
    )

    # 3. Escrow funding (irrelevant but adds noise)
    cur.execute(
        "INSERT INTO escrow_funding (id, ipo_id, funding_date, amount_billion) VALUES (?,?,?,?)",
        (1, 1, "2008-03-21", -3.0),
    )

    # 4. Conversions (irrelevant)
    cur.execute(
        "INSERT INTO conversions (id, ipo_id, from_class, to_class, conversion_rate, conversion_date) VALUES (?,?,?,?,?,?)",
        (1, 1, "B", "A", 0.71, "2008-03-22"),
    )

    # 5. Miscellaneous transactions — generate a handful of random entries
    for i in range(10):
        cur.execute(
            "INSERT INTO misc_transactions (txn_date, description, amount_billion) VALUES (?,?,?)",
            (
                _random_date(date(2008, 1, 1), date(2009, 12, 31)),
                f"Random FX swap txn #{i+1}",
                round(random.uniform(-5.0, 5.0), 3),
            ),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
