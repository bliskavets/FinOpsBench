import argparse
import sqlite3
from pathlib import Path
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py (step-5)
==========================================
A *richer* synthetic finance database intended to make tool-based reasoning
harder (but still fully solvable).

Major differences vs. the simple DB built in *synthetic_db_generator.py*:
-----------------------------------------------------------------------
1.  Two-level schema – we separate *categories* (high-level buckets shown in
    the SEC table) from the *metrics* that belong to each category.
2.  A third table – `option_grants` – contains dozens of individual grant
    lots.  These are *not* required to answer the target question but they add
    distracting depth (an LLM may decide to dig into them anyway).
3.  Extra, irrelevant plan categories are inserted (e.g., an ESPP and an old
    director stock plan) to increase the search space.
4.  The authoritative numbers needed to reproduce the answer remain embedded
    in the rows whose *category.name* is either of the two real buckets **or**
    the pre-aggregated "total" row.  All other data is noise.

Schema
------
Table: plan_categories
    category_id INTEGER PRIMARY KEY AUTOINCREMENT
    name        TEXT UNIQUE NOT NULL      -- e.g., "equity compensation …"
    approved    INTEGER                   -- 1 = approved by shareholders
    notes       TEXT

Table: plan_metrics  (snapshot as of 31-Dec-2003)
    metric_id           INTEGER PRIMARY KEY AUTOINCREMENT
    category_id         INTEGER  NOT NULL REFERENCES plan_categories(category_id)
    outstanding_shares  INTEGER  NOT NULL    -- column (a)
    weighted_avg_price  REAL     NOT NULL    -- column (b)
    remaining_available INTEGER  NOT NULL    -- column (c)

Table: option_grants   (toy data, distractor only)
    grant_id     INTEGER PRIMARY KEY AUTOINCREMENT
    category_id  INTEGER NOT NULL REFERENCES plan_categories(category_id)
    grant_date   TEXT    NOT NULL             -- ISO date
    shares       INTEGER NOT NULL             -- still outstanding
    price        REAL    NOT NULL             -- exercise price

Only the *plan_metrics* rows are needed to obtain the correct answer – the
other pieces exist solely to deepen the environment.
"""


# ---------------------------------------------------------------------------
# Constants – the numbers that appear in the scenario disclosure (authoritative)
# ---------------------------------------------------------------------------
APPROVED_OUTSTANDING = 29_061_549
APPROVED_WAVG_PRICE  = 13.80
APPROVED_REMAINING   = 16_720_238

NOTAPP_OUTSTANDING   = 11_754_222
NOTAPP_WAVG_PRICE    = 13.09
NOTAPP_REMAINING     = 225_609

TOTAL_OUTSTANDING    = 40_815_771
TOTAL_WAVG_PRICE     = 13.59
TOTAL_REMAINING      = 16_945_847


# ---------------------------------------------------------------------------
# Helper routines
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        DROP TABLE IF EXISTS option_grants;
        DROP TABLE IF EXISTS plan_metrics;
        DROP TABLE IF EXISTS plan_categories;

        CREATE TABLE plan_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            approved    INTEGER,         -- 1/0, NULL for aggregated rows
            notes       TEXT
        );

        CREATE TABLE plan_metrics (
            metric_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id         INTEGER NOT NULL REFERENCES plan_categories(category_id),
            outstanding_shares  INTEGER NOT NULL,
            weighted_avg_price  REAL    NOT NULL,
            remaining_available INTEGER NOT NULL
        );

        CREATE TABLE option_grants (
            grant_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL REFERENCES plan_categories(category_id),
            grant_date   TEXT    NOT NULL,
            shares       INTEGER NOT NULL,
            price        REAL    NOT NULL
        );
        """
    )


def _insert_category(cur: sqlite3.Cursor, name: str, approved: int | None, notes: str | None = None) -> int:
    cur.execute(
        """
        INSERT INTO plan_categories (name, approved, notes)
        VALUES (?, ?, ?);
        """,
        (name, approved, notes),
    )
    return cur.lastrowid


def _insert_metric_row(cur: sqlite3.Cursor, category_id: int, os_shares: int, wavg_price: float, remaining: int) -> None:
    cur.execute(
        """
        INSERT INTO plan_metrics (category_id, outstanding_shares, weighted_avg_price, remaining_available)
        VALUES (?, ?, ?, ?);
        """,
        (category_id, os_shares, wavg_price, remaining),
    )


def _generate_noise_grants(cur: sqlite3.Cursor, category_id: int, total_shares: int) -> None:
    """Populate `option_grants` with many tiny rows whose *sum* equals total_shares.

    They serve as a red herring – the agent **could** aggregate them to recover
    the disclosure figures, but doing so is unnecessary and time-consuming.
    """
    shares_left = total_shares
    rng = random.Random(2024)  # reproducible

    while shares_left > 0:
        lot = min(rng.randint(50_000, 2_000_000), shares_left)
        price = round(rng.uniform(10.0, 17.0), 2)

        # Very coarse attempt to keep the weighted-average near the real values –
        # using random prices in a narrow band is good enough because we never
        # query this table during the upright solution path.
        cur.execute(
            """
            INSERT INTO option_grants (category_id, grant_date, shares, price)
            VALUES (?, ?, ?, ?);
            """,
            (
                category_id,
                (date(2001, 1, 1) + timedelta(days=rng.randint(0, 800))).isoformat(),
                lot,
                price,
            ),
        )
        shares_left -= lot


# ---------------------------------------------------------------------------
# Build DB – main entry point
# ---------------------------------------------------------------------------

def build_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)

    # 1) Real disclosure categories ------------------------------------------------
    approved_id = _insert_category(
        cur,
        "equity compensation plans approved by security holders",
        1,
    )
    not_approved_id = _insert_category(
        cur,
        "equity compensation plans not approved by security holders (1)",
        0,
    )

    # 2) Aggregated TOTAL bucket ---------------------------------------------------
    total_id = _insert_category(cur, "total", None, "Pre-aggregated row from disclosure")

    # 3) Irrelevant extra plans ----------------------------------------------------
    espp_id = _insert_category(cur, "employee stock purchase plan", 1)
    directors_id = _insert_category(cur, "director stock plan (legacy)", 1)

    # 4) Insert metric snapshots ---------------------------------------------------
    _insert_metric_row(cur, approved_id, APPROVED_OUTSTANDING, APPROVED_WAVG_PRICE, APPROVED_REMAINING)
    _insert_metric_row(cur, not_approved_id, NOTAPP_OUTSTANDING, NOTAPP_WAVG_PRICE, NOTAPP_REMAINING)
    _insert_metric_row(cur, total_id, TOTAL_OUTSTANDING, TOTAL_WAVG_PRICE, TOTAL_REMAINING)

    # Plausible but irrelevant numbers for the two noise plans
    _insert_metric_row(cur, espp_id, 1_250_000, 6.75, 3_750_000)
    _insert_metric_row(cur, directors_id, 350_000, 18.25, 150_000)

    # 5) Fill the option_grants table with distracting detail ----------------------
    for cid, shares_target in [
        (approved_id, APPROVED_OUTSTANDING),
        (not_approved_id, NOTAPP_OUTSTANDING),
    ]:
        _generate_noise_grants(cur, cid, shares_target)

    # A few random grants for the irrelevant categories as well
    _generate_noise_grants(cur, espp_id, 1_250_000)
    _generate_noise_grants(cur, directors_id, 350_000)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="SQLite DB output path"
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
