import argparse
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Finance DB Generator
=======================================
This script produces **synthetic_finance.db** with a richer schema and a fair
amount of distracting / irrelevant data so that tool-using agents have to
follow a slightly longer reasoning chain to obtain the coupon rate that is
needed for answering the target question.

Schema (overview)
-----------------
1. mergers               – one row per M&A transaction.
2. instruments           – debt instruments issued as a consequence of a
                           merger (may include multiple per merger).
3. coupons               – one-to-many table holding coupon schedules; the
                           annual coupon for an instrument must be fetched
                           here (nothing is stored in *instruments* except
                           principal).
4. hedges                – (noise) derivatives linked to particular
                           instruments. Not required for the task.
5. payments_schedule     – (noise) individual coupon payment dates & cash
                           flows. Not required for the task.

Only the combination instruments → coupons is required for the solution, but
additional tables/rows are inserted to make the DB appear more realistic and
increase the branching factor for potential agents.
"""

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # overwrite on every run for repeatability

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --------------------------------------------------
    # Core tables
    # --------------------------------------------------
    cur.execute(
        """CREATE TABLE mergers (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                close_year  INTEGER
           );"""
    )

    cur.execute(
        """CREATE TABLE instruments (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                merger_id        INTEGER NOT NULL,
                description      TEXT,
                principal_musd   REAL,            -- principal, in millions USD
                maturity_year    INTEGER,
                payment_freq     TEXT,            -- e.g. 'semi-annual', 'quarterly'
                FOREIGN KEY (merger_id) REFERENCES mergers(id)
           );"""
    )

    cur.execute(
        """CREATE TABLE coupons (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                instrument_id    INTEGER NOT NULL,
                rate_percent     REAL,            -- annual coupon rate in %
                start_year       INTEGER,
                end_year         INTEGER,
                type             TEXT,            -- 'fixed' / 'floating'
                FOREIGN KEY (instrument_id) REFERENCES instruments(id)
           );"""
    )

    # --------------------------------------------------
    # Noise / flavour tables (not required by tools)
    # --------------------------------------------------
    cur.execute(
        """CREATE TABLE hedges (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                instrument_id    INTEGER,
                derivative_type  TEXT,
                fixed_rate       REAL,
                notional_musd    REAL,
                start_year       INTEGER,
                end_year         INTEGER,
                FOREIGN KEY (instrument_id) REFERENCES instruments(id)
           );"""
    )

    cur.execute(
        """CREATE TABLE payments_schedule (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                instrument_id    INTEGER,
                payment_date     TEXT,
                cash_flow_musd   REAL,
                FOREIGN KEY (instrument_id) REFERENCES instruments(id)
           );"""
    )

    # --------------------------------------------------
    # Populate data
    # --------------------------------------------------

    # 1) The **target** merger & instrument --------------------------------
    cur.execute("INSERT INTO mergers (name, close_year) VALUES (?, ?);", ("Certegy", 2006))
    certegy_id = cur.lastrowid

    cur.execute(
        """INSERT INTO instruments
                (merger_id, description, principal_musd, maturity_year, payment_freq)
           VALUES (?, ?, ?, ?, ?);""",
        (
            certegy_id,
            "Unsecured 4.75% fixed-rate notes (Certegy deal)",
            200.0,        # principal in millions
            2008,
            "semi-annual",
        ),
    )
    certegy_notes_id = cur.lastrowid

    # Coupon schedule – single fixed rate covering entire life
    cur.execute(
        """INSERT INTO coupons
                (instrument_id, rate_percent, start_year, end_year, type)
           VALUES (?, ?, ?, ?, ?);""",
        (certegy_notes_id, 4.75, 2005, 2008, "fixed"),
    )

    # An **unrelated** floating-rate coupon row for same instrument to confuse
    cur.execute(
        """INSERT INTO coupons (instrument_id, rate_percent, start_year, end_year, type)
           VALUES (?, ?, ?, ?, ?);""",
        (certegy_notes_id, 0.0, 2005, 2005, "floating"),
    )

    # Hedges – purely noise
    cur.execute(
        """INSERT INTO hedges
                (instrument_id, derivative_type, fixed_rate, notional_musd, start_year, end_year)
           VALUES (?, ?, ?, ?, ?, ?);""",
        (
            certegy_notes_id,
            "pay-fixed swap",
            5.40,
            350.0,
            2005,
            2008,
        ),
    )

    # 2) Extra merger with multiple instruments, including one with coupon
    #    schedules that *change* over time – more distraction -------------
    cur.execute("INSERT INTO mergers (name, close_year) VALUES (?, ?);", ("ExampleAcq", 2005))
    ex_acq_id = cur.lastrowid

    # Floating-rate term loan
    cur.execute(
        """INSERT INTO instruments
                (merger_id, description, principal_musd, maturity_year, payment_freq)
           VALUES (?, ?, ?, ?, ?);""",
        (
            ex_acq_id,
            "Senior secured term loan (ExampleAcq)",
            350.0,
            2012,
            "quarterly",
        ),
    )
    term_loan_id = cur.lastrowid

    # Coupon rows (floating)
    cur.executemany(
        "INSERT INTO coupons (instrument_id, rate_percent, start_year, end_year, type) VALUES (?,?,?,?,?);",
        [
            (term_loan_id, 4.00, 2005, 2006, "floating"),
            (term_loan_id, 4.50, 2006, 2007, "floating"),
            (term_loan_id, 5.20, 2007, 2012, "floating"),
        ],
    )

    # Plain vanilla notes unrelated to any merger (company internal debt)
    cur.execute("INSERT INTO mergers (name, close_year) VALUES (?, ?);", ("Standalone", 2010))
    standalone_id = cur.lastrowid

    cur.executemany(
        """INSERT INTO instruments
                (merger_id, description, principal_musd, maturity_year, payment_freq)
           VALUES (?, ?, ?, ?, ?);""",
        [
            (
                standalone_id,
                "5.125% senior notes",
                500.0,
                2020,
                "semi-annual",
            ),
            (
                standalone_id,
                "6.000% senior notes",
                300.0,
                2025,
                "semi-annual",
            ),
        ],
    )

    # Coupons for those notes
    cur.executemany(
        "INSERT INTO coupons (instrument_id, rate_percent, start_year, end_year, type) VALUES (?,?,?,?,?);",
        [
            (term_id := term_loan_id + 1, 5.125, 2010, 2020, "fixed"),
            (term_id + 1, 6.0, 2015, 2025, "fixed"),
        ],
    )

    # --------------------------------------------------
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
