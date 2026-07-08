import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic database generator.
This version fixes the edge-case bug that occasionally produced an
``ValueError: empty range for randrange()`` when the randomly chosen lower
bound exceeded the upper bound while creating synthetic *daily* transaction
rows.

The bug occurred because the previous implementation attempted to choose a
random integer between ``int(total_shares * 0.05)`` and ``max_for_day``
without guaranteeing that ``max_for_day`` (the number of shares that can still
be allocated on the current day) was **≥** that lower bound.

The new implementation guarantees a **valid non-empty range** at every step
by computing the *maximum* shares that can be used today *first*, then drawing
from ``[1, max_for_day]``.  This always yields a legal value because
``max_for_day`` is at least 1 (we keep one share in reserve for every
remaining day).
"""

###############################################################################
#                               Static data                                   #
###############################################################################

COMPANIES = [
    (1, "PNC", "The PNC Financial Services Group, Inc."),
    (2, "C",   "Citigroup Inc."),
    (3, "JPM", "JPMorgan Chase & Co."),
]

# id, company_id, start_date, end_date, approval_date, total_authorised_shares, remarks
PROGRAMS = [
    # --- PNC programmes -----------------------------------------------------
    (1, 1, "2016-07-01", "2017-06-30", "2016-06-29", 100_000_000, "CCAR-2016 programme"),
    (2, 1, "2015-04-01", "2016-06-30", "2015-03-11", 100_000_000, "Legacy 2015 programme"),
    # --- Other banks --------------------------------------------------------
    (3, 2, "2016-07-01", "2017-06-30", "2016-06-29",  50_000_000, "Citi 2016"),
    (4, 3, "2016-01-01", "2016-12-31", "2015-12-15",  75_000_000, "JPM 2016"),
]

# programme_id, month (YYYY-MM), shares_thousands, avg_price
MONTHLY_STATS = [
    # ---------------- Relevant PNC data (these three rows are the ONLY ones
    # that matter for the answer) -------------------------------------------
    (1, "2016-10", 2277,  91.15),
    (1, "2016-11", 1243, 103.50),
    (1, "2016-12", 1449, 115.65),

    # --------------- Distractor months for the same programme --------------
    (1, "2016-08",  900,  88.40),
    (1, "2016-09", 1100,  89.75),
    (1, "2017-01", 1300, 118.10),

    # --------------- Legacy programme (does not overlap with Q4-2016) ------
    (2, "2016-03", 1500,  86.20),
    (2, "2016-04", 1600,  87.30),

    # --------------- Other companies ---------------------------------------
    (3, "2016-10", 3000,  55.60),
    (4, "2016-12", 2800,  70.25),
]

###############################################################################
#                               Helpers                                       #
###############################################################################

def _create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables so that the script is idempotent ------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS daily_repurchase_transactions;
        DROP TABLE IF EXISTS monthly_repurchase_stats;
        DROP TABLE IF EXISTS repurchase_programs;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Companies --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY,
            ticker      TEXT NOT NULL UNIQUE,
            name        TEXT NOT NULL
        )
        """
    )

    # Repurchase programmes --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE repurchase_programs (
            program_id               INTEGER PRIMARY KEY,
            company_id               INTEGER NOT NULL,
            start_date               TEXT NOT NULL,   -- ISO YYYY-MM-DD
            end_date                 TEXT NOT NULL,
            approval_date            TEXT,
            total_authorised_shares  INTEGER,         -- absolute shares
            remarks                  TEXT,
            FOREIGN KEY(company_id)  REFERENCES companies(company_id)
        )
        """
    )

    # Monthly aggregates -----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE monthly_repurchase_stats (
            program_id        INTEGER NOT NULL,
            month             TEXT NOT NULL,   -- ISO YYYY-MM
            shares_thousands  REAL NOT NULL,
            average_price     REAL NOT NULL,
            PRIMARY KEY (program_id, month),
            FOREIGN KEY(program_id) REFERENCES repurchase_programs(program_id)
        )
        """
    )

    # Daily transactions (noise) --------------------------------------------
    cur.execute(
        """
        CREATE TABLE daily_repurchase_transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id     INTEGER NOT NULL,
            trade_date     TEXT NOT NULL,      -- ISO YYYY-MM-DD
            shares         INTEGER NOT NULL,   -- absolute number of shares
            price          REAL NOT NULL,
            FOREIGN KEY(program_id) REFERENCES repurchase_programs(program_id)
        )
        """
    )

    conn.commit()


def _populate_static_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT INTO companies VALUES (?,?,?)", COMPANIES)
    cur.executemany("INSERT INTO repurchase_programs VALUES (?,?,?,?,?,?,?)", PROGRAMS)
    cur.executemany("INSERT INTO monthly_repurchase_stats VALUES (?,?,?,?)", MONTHLY_STATS)
    conn.commit()


def _populate_daily_transactions(conn: sqlite3.Connection):
    """Generate pseudo-random daily data that reconciles with the monthly rows.

    Each ``monthly_repurchase_stats`` record is expanded into *ten* synthetic
    trading-day rows whose summed share count equals the monthly total.  A
    small price jitter (±2 %) is applied around the reported monthly average
    price.  These granular rows act solely as *noise* for agentic models and
    are NOT required for the correct reasoning path.
    """

    random.seed(42)  # deterministic -> reproducible datasets
    cur = conn.cursor()

    for program_id, month, shares_k, avg_price in MONTHLY_STATS:
        total_shares = int(round(shares_k * 1_000))  # convert "thousands" → absolute
        shares_remaining = total_shares

        for day in range(1, 11):
            remaining_days = 10 - day  # days AFTER the current one

            if remaining_days == 0:
                # Last day → take whatever is left so that totals reconcile.
                shares_today = shares_remaining
            else:
                # Ensure at least 1 share is left for every *future* day.
                max_for_day = shares_remaining - remaining_days
                # Draw randomly from [1, max_for_day].  This range is *always*
                # valid because ``max_for_day`` ≥ 1 by construction.
                shares_today = random.randint(1, max_for_day)

            # Update running tally ------------------------------------------------
            shares_remaining -= shares_today

            # Price: ±2 % jitter --------------------------------------------------
            price = round(avg_price * random.uniform(0.98, 1.02), 2)

            trade_date = f"{month}-{day:02d}"
            cur.execute(
                """
                INSERT INTO daily_repurchase_transactions
                       (program_id, trade_date, shares, price)
                VALUES (?,?,?,?)
                """,
                (program_id, trade_date, shares_today, price),
            )

        # Sanity check: we should have allocated exactly *all* shares.
        assert shares_remaining == 0, (
            f"Internal error: {shares_remaining} shares left over for {month} programme {program_id}"
        )

    conn.commit()


def create_augmented_db(path: Path):
    conn = sqlite3.connect(path)
    _create_tables(conn)
    _populate_static_tables(conn)
    _populate_daily_transactions(conn)
    conn.close()

###############################################################################
#                                 CLI                                         #
###############################################################################


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)
    print(f"Augmented synthetic finance database created at '{db_path}'.")


if __name__ == "__main__":
    main()
