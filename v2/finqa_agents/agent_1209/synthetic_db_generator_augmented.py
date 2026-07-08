import argparse
import sqlite3
from pathlib import Path

"""
This *augmented* generator creates a richer schema than the minimal one used in the
first part of the assignment.  We now have:

1. schedule_summary               – one row per schedule (think: table-level metadata)
2. schedule_year_breakdown        – one row per (schedule, year_label) pair
3. schedule_currency              – indicates the currency in which the schedule is
                                     denominated (to add noise; the answer never relies
                                     on it because every schedule in this tiny universe
                                     is in USD).

We also introduce _uninvolved_ schedules to lure an LLM agent into potential dead ends.
Only **schedule_id = 1** is actually relevant for the question that will ultimately be
asked.  All other schedules are decoys with realistic-looking numbers.

The amounts are stored exactly as they appear in the narrative: **in thousands of
USD**.
"""

#####################
# DATA DEFINITIONS  #
#####################

# schedule_id, description
SCHEDULES = [
    (
        1,
        "Operating lease receipts schedule (non-cancelable) as of 2006-12-31",
    ),
    (
        2,
        "Capital lease receipts schedule as of 2006-12-31",  # decoy
    ),
    (
        3,
        "Service revenue schedule (projected) 2007-2012",  # another decoy
    ),
]

# schedule_id, year_label, amount_in_thousands
BREAKDOWNS = [
    # --- Schedule 1 : **the real one we care about** ------------------------------------
    (1, "2007", 1_131_677),
    (1, "2008", 1_127_051),
    (1, "2009", 1_091_778),
    (1, "2010", 959_828),
    (1, "2011", 769_028),
    (1, "thereafter", 2_305_040),
    (1, "total", 7_384_402),
    # --- Schedule 2 : decoy capital lease receipts ---------------------------------------
    (2, "2007", 210_000),
    (2, "2008", 190_000),
    (2, "2009", 170_000),
    (2, "thereafter", 600_000),
    (2, "total", 1_170_000),
    # --- Schedule 3 : decoy service revenue ---------------------------------------------
    (3, "2007", 55_000),
    (3, "2008", 60_000),
    (3, "2009", 65_000),
    (3, "2010", 70_000),
    (3, "2011", 75_000),
    (3, "2012", 80_000),
    (3, "total", 405_000),
]

# schedule_id, currency_code – kept trivial for now but could be diversified later.
CURRENCIES = [
    (1, "USD"),
    (2, "USD"),
    (3, "USD"),
]

############################
#  DB-BUILDING FUNCTIONS   #
############################

def build_database(db_path: str):
    # Ensure directory exists so "sqlite3" doesn't choke when the user passes a nested path.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Drop previous versions so rerunning the generator is idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS schedule_year_breakdown;
        DROP TABLE IF EXISTS schedule_currency;
        DROP TABLE IF EXISTS schedule_summary;
        """
    )

    # 1. schedule_summary
    cur.execute(
        """
        CREATE TABLE schedule_summary (
            schedule_id INTEGER PRIMARY KEY,
            description TEXT NOT NULL
        )
        """
    )

    # 2. schedule_year_breakdown
    cur.execute(
        """
        CREATE TABLE schedule_year_breakdown (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id INTEGER NOT NULL,
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (schedule_id) REFERENCES schedule_summary(schedule_id)
        )
        """
    )

    # 3. schedule_currency  (adds noise, not required to answer task)
    cur.execute(
        """
        CREATE TABLE schedule_currency (
            schedule_id INTEGER PRIMARY KEY,
            currency_code TEXT NOT NULL,
            FOREIGN KEY (schedule_id) REFERENCES schedule_summary(schedule_id)
        )
        """
    )

    # Populate tables.
    cur.executemany(
        "INSERT INTO schedule_summary (schedule_id, description) VALUES (?, ?);", SCHEDULES
    )
    cur.executemany(
        "INSERT INTO schedule_year_breakdown (schedule_id, year_label, amount_thousands) VALUES (?, ?, ?);",
        BREAKDOWNS,
    )
    cur.executemany(
        "INSERT INTO schedule_currency (schedule_id, currency_code) VALUES (?, ?);",
        CURRENCIES,
    )

    con.commit()
    con.close()

################
# CLI WRAPPER  #
################

def _parse_args():
    p = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    p.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Where to write the SQLite database.",
    )
    return p.parse_args()


def main():
    args = _parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()