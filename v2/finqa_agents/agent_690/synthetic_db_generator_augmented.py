import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This *augmented* version of the database generator intentionally produces a
# richer, more cluttered schema than the minimal variant.  The goal is to force
# the downstream agent to reason through additional (distracting) tables and
# rows while still keeping the relevant facts accessible.
#
#  Schema overview (all dates are stored as ISO-8601 strings):
#
#    1. share_repurchase_programs
#         program_id         INTEGER  PK
#         name               TEXT
#         authorization_bn   REAL     -- authorised amount in *billions* USD
#         start_date         TEXT
#         is_active          INTEGER  (0/1)
#
#    2. share_repurchase_transactions
#         tx_id              INTEGER  PK
#         program_id         INTEGER  FK → share_repurchase_programs.program_id
#         tx_date            TEXT
#         shares_mn          REAL     -- shares repurchased in *millions*
#         cash_mn            REAL     -- cash spent in *millions* USD
#
#    3. share_repurchase_cumulative
#         program_id         INTEGER  FK
#         as_of_date         TEXT
#         cumulative_shares_mn  REAL  -- cumulative shares (millions)
#         cumulative_cash_bn    REAL  -- cumulative cash (billions)
#         PRIMARY KEY (program_id, as_of_date)
#
# The *answer-critical* facts live in (program_id = 1, as_of_date = "2012-12-31").
# Extra programmes / transactions are added to increase "noise".
# -----------------------------------------------------------------------------

SEED = 42  # deterministic randomness for repeatability
random.seed(SEED)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def daterange(start: date, end: date, step: int = 30):
    """Yield dates between *start* and *end* every *step* days (inclusive)."""
    curr = start
    delta = timedelta(days=step)
    while curr <= end:
        yield curr
        curr += delta


def create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS share_repurchase_programs (
            program_id       INTEGER PRIMARY KEY,
            name             TEXT NOT NULL,
            authorization_bn REAL NOT NULL,
            start_date       TEXT NOT NULL,
            is_active        INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS share_repurchase_transactions (
            tx_id      INTEGER PRIMARY KEY,
            program_id INTEGER NOT NULL,
            tx_date    TEXT NOT NULL,
            shares_mn  REAL NOT NULL,
            cash_mn    REAL NOT NULL,
            FOREIGN KEY (program_id) REFERENCES share_repurchase_programs(program_id)
        );

        CREATE TABLE IF NOT EXISTS share_repurchase_cumulative (
            program_id            INTEGER NOT NULL,
            as_of_date            TEXT    NOT NULL,
            cumulative_shares_mn  REAL    NOT NULL,
            cumulative_cash_bn    REAL    NOT NULL,
            PRIMARY KEY (program_id, as_of_date),
            FOREIGN KEY (program_id) REFERENCES share_repurchase_programs(program_id)
        );
        """
    )


# -----------------------------------------------------------------------------
# Data seeding
# -----------------------------------------------------------------------------

def seed_programs(cur: sqlite3.Cursor):
    programs = [
        # programme relevant to the answer
        (1, "2010 Share Repurchase Programme", 6.5, "2010-10-15", 1),
        # noise programmes
        (2, "2013 Accelerated Buy-back", 3.0, "2013-05-01", 0),
        (3, "2015 Opportunistic Buy-back", 10.0, "2015-01-10", 1),
    ]
    cur.executemany(
        """
        INSERT INTO share_repurchase_programs
              (program_id, name, authorization_bn, start_date, is_active)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(program_id) DO NOTHING;
        """,
        programs,
    )


def seed_transactions_and_cumulative(cur: sqlite3.Cursor):
    # -----------------------------
    # Programme 1 – real data path
    # -----------------------------
    programme_1_dates = list(
        daterange(date(2010, 11, 1), date(2012, 12, 1), step=30)
    )
    total_shares = 0.0  # millions
    total_cash = 0.0    # millions
    tx_id_seq = 1

    for d in programme_1_dates:
        # small pseudo-random amounts per month
        shares = round(random.uniform(0.5, 3.0), 2)  # millions
        price  = round(random.uniform(80.0, 95.0), 2)  # $ per share
        cash   = round(shares * price, 2)  # millions USD

        total_shares += shares
        total_cash   += cash

        cur.execute(
            """
            INSERT INTO share_repurchase_transactions
                  (tx_id, program_id, tx_date, shares_mn, cash_mn)
            VALUES (?, 1, ?, ?, ?)
            """,
            (tx_id_seq, d.isoformat(), shares, cash),
        )
        tx_id_seq += 1

        # record cumulative snapshot at quarter-ends
        if d.month in {3, 6, 9, 12} and d.day == 1:
            cash_bn = round(total_cash / 1_000, 3)  # convert to billions
            cur.execute(
                """
                INSERT OR REPLACE INTO share_repurchase_cumulative
                      (program_id, as_of_date, cumulative_shares_mn, cumulative_cash_bn)
                VALUES (1, ?, ?, ?)
                """,
                (d.isoformat(), round(total_shares, 3), cash_bn),
            )

    # Force the *exact* disclosure figures on 2012-12-31
    disclosed_shares = 54.3  # millions
    disclosed_cash_bn = 4.2  # billions
    cur.execute(
        """
        INSERT OR REPLACE INTO share_repurchase_cumulative
              (program_id, as_of_date, cumulative_shares_mn, cumulative_cash_bn)
        VALUES (1, '2012-12-31', ?, ?)
        """,
        (disclosed_shares, disclosed_cash_bn),
    )

    # --------------------------------------
    # Noise programmes (IDs 2 & 3)
    # --------------------------------------
    for prog_id in (2, 3):
        prog_dates = list(daterange(date(2013 if prog_id == 2 else 2015, 1, 1),
                                    date(2013 if prog_id == 2 else 2015, 12, 1),
                                    step=30))
        tot_sh = 0.0
        tot_cash = 0.0
        for d in prog_dates:
            shares = round(random.uniform(0.2, 1.5), 2)
            price  = round(random.uniform(70.0, 120.0), 2)
            cash   = round(shares * price, 2)

            tot_sh += shares
            tot_cash += cash

            cur.execute(
                """
                INSERT INTO share_repurchase_transactions
                      (tx_id, program_id, tx_date, shares_mn, cash_mn)
                VALUES (?, ?, ?, ?, ?)
                """,
                (tx_id_seq, prog_id, d.isoformat(), shares, cash),
            )
            tx_id_seq += 1

        # one cumulative snapshot at year-end for noise
        cash_bn_noise = round(tot_cash / 1_000, 3)
        cur.execute(
            """
            INSERT OR REPLACE INTO share_repurchase_cumulative
                  (program_id, as_of_date, cumulative_shares_mn, cumulative_cash_bn)
            VALUES (?, ?, ?, ?)
            """,
            (prog_id, f"{d.year}-12-31", round(tot_sh, 3), cash_bn_noise),
        )


# -----------------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        create_schema(cur)
        seed_programs(cur)
        seed_transactions_and_cumulative(cur)
        conn.commit()

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
