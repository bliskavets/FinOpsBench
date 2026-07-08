import argparse
import os
import random
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# Synthetic (Augmented) Finance DB Generator
# ---------------------------------------------------------------------------
# The purpose of the *augmented* generator is to inflate the schema and amount
# of data compared with the minimal database so that an agent must reason
# through additional joins / filters in order to retrieve the figures relevant
# to the question (`126` and `96` millions for 2016 and 2017 floating-rate
# notes).  Extra, distracting rows are inserted that should NOT be included in
# the final computation, thereby increasing the complexity of the environment.
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    """Create a richer SQLite database modelling multiple debt instruments,
    their characteristics and yearly payment schedules.
    """
    # Start from a clean slate ------------------------------------------------
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # 1) debt_instruments – master table describing each instrument
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE debt_instruments (
            instrument_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_code TEXT  NOT NULL,          -- e.g. FRN2016, BOND20A
            description     TEXT,
            debt_type       TEXT  NOT NULL,          -- note, bond, loan, etc.
            rate_type       TEXT  NOT NULL,          -- floating, fixed, zero
            issue_year      INTEGER NOT NULL,
            maturity_year   INTEGER NOT NULL,
            currency        TEXT  DEFAULT 'USD'
        );
        """
    )

    # -------------------------------------------------------------------
    # 2) payment_schedule – cash obligations for each instrument by year
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE payment_schedule (
            schedule_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL,
            payment_year  INTEGER NOT NULL,
            amount_million REAL    NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES debt_instruments(instrument_id)
        );
        """
    )

    # Helper to add an instrument and optionally populate payments ----------
    def add_instrument(code, desc, debt_type, rate_type, issue_year, maturity_year,
                       yearly_payments):
        cur.execute(
            """INSERT INTO debt_instruments
                   (instrument_code, description, debt_type, rate_type,
                    issue_year, maturity_year)
                 VALUES (?, ?, ?, ?, ?, ?);""",
            (code, desc, debt_type, rate_type, issue_year, maturity_year),
        )
        ins_id = cur.lastrowid
        for year, amount in yearly_payments.items():
            cur.execute(
                """INSERT INTO payment_schedule
                       (instrument_id, payment_year, amount_million)
                     VALUES (?, ?, ?);""",
                (ins_id, year, amount),
            )

    # ---------------- Required data for the task ---------------------------
    # 2016 floating-rate note
    add_instrument(
        code="FRN2016",
        desc="Floating rate note with put option – current portion of long-term debt",
        debt_type="note",
        rate_type="floating",
        issue_year=2011,
        maturity_year=2016,
        yearly_payments={2016: 126},  # million USD
    )

    # 2017 floating-rate note
    add_instrument(
        code="FRN2017",
        desc="Floating rate note (separately disclosed in long-term debt table)",
        debt_type="note",
        rate_type="floating",
        issue_year=2012,
        maturity_year=2017,
        yearly_payments={2017: 96},
    )

    # ---------------- Distractor / noise data ------------------------------
    random.seed(42)
    current_year = datetime.now().year
    rate_types = ["floating", "fixed", "zero"]
    debt_types = ["bond", "note", "loan"]

    for idx in range(50):  # create 50 extra instruments
        code = f"RND{idx:03d}"
        debt_type = random.choice(debt_types)
        rate_type = random.choice(rate_types)
        issue_year = random.randint(2005, 2020)
        maturity_year = issue_year + random.randint(3, 15)
        desc = f"Synthetic instrument {idx} ({rate_type} {debt_type})"

        # Payment schedule: random years between issue and maturity inclusive
        years = random.sample(range(issue_year, maturity_year + 1), k=random.randint(1, 4))
        payments = {year: round(random.uniform(10, 500), 2) for year in years}

        add_instrument(code, desc, debt_type, rate_type, issue_year, maturity_year, payments)

    # Commit and close -------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point (CLI)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at '{args.output}'.")


if __name__ == "__main__":
    main()
