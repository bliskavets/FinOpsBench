import argparse
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
=====================================

Creates a richer SQLite database that models individual debt instruments and
their maturity schedules.  The structure intentionally introduces distractions
(recoursed debt, additional instruments, etc.) so that an agent must navigate
multiple tables and filter correctly to arrive at the answer.

Schema
------
1. instruments
    id          INTEGER PRIMARY KEY
    name        TEXT            -- Human-readable identifier (e.g. "NR1")
    debt_type   TEXT            -- Either "non-recourse" or "recourse"

2. maturity_schedule
    instrument_id   INTEGER     -- FK to instruments(id)
    maturity_label  TEXT        -- e.g. "2011", "thereafter"
    amount_millions REAL        -- Numeric amount in millions of USD

Only *non-recourse* instruments contain the data needed to answer the task,
but the presence of additional *recourse* instruments makes the environment
more realistic and challenging.
"""

#######################################################################
# Hard-coded deterministic data so tests are reproducible.            #
#######################################################################

# Helper type aliases for readability
Instrument = Tuple[int, str, str]  # (id, name, debt_type)
ScheduleRow = Tuple[int, str, float]  # (instrument_id, maturity_label, amount)

# --------------------------------------------------------------------
# Non-recourse instruments (relevant to the question)
# --------------------------------------------------------------------
NON_RECOURSE_INSTRUMENTS: List[Instrument] = [
    (1, "NR1", "non-recourse"),
    (2, "NR2", "non-recourse"),
    (3, "NR3", "non-recourse"),
]

# Manual allocation of amounts so that the aggregate exactly matches
# the original table in the scenario (values in millions USD).
_NR_SCHEDULE_VALUES = {
    1: {
        "2011": 1000.0,
        "2012": 300.0,
        "2013": 400.0,
        "2014": 1000.0,
        "2015": 600.0,
        "thereafter": 4000.0,
    },
    2: {
        "2011": 1000.0,
        "2012": 200.0,
        "2013": 300.0,
        "2014": 500.0,
        "2015": 300.0,
        "thereafter": 3000.0,
    },
    3: {
        "2011": 577.0,
        "2012": 157.0,
        "2013": 253.0,
        "2014": 339.0,
        "2015": 238.0,
        "thereafter": 957.0,
    },
}

# --------------------------------------------------------------------
# Additional recourse instruments (noise / distraction)
# --------------------------------------------------------------------
RECOURSE_INSTRUMENTS: List[Instrument] = [
    (4, "RC1", "recourse"),
    (5, "RC2", "recourse"),
    (6, "RC3", "recourse"),
]

# For the purposes of the task, exact values do not matter as long as they
# are reasonable and *different* from the non-recourse schedule.
_RC_SCHEDULE_VALUES = {
    4: {
        "2011": 1500.0,
        "2012": 800.0,
        "2013": 600.0,
        "2014": 700.0,
        "2015": 450.0,
        "thereafter": 2000.0,
    },
    5: {
        "2011": 900.0,
        "2012": 400.0,
        "2013": 500.0,
        "2014": 600.0,
        "2015": 350.0,
        "thereafter": 1200.0,
    },
    6: {
        "2011": 800.0,
        "2012": 300.0,
        "2013": 450.0,
        "2014": 550.0,
        "2015": 300.0,
        "thereafter": 1100.0,
    },
}

#######################################################################
# Database creation logic                                             #
#######################################################################

def _flatten_schedule(values_dict: dict) -> List[ScheduleRow]:
    """Convert nested dict {inst_id: {label: amt}} -> List of tuples."""
    rows: List[ScheduleRow] = []
    for inst_id, sched in values_dict.items():
        for label, amt in sched.items():
            rows.append((inst_id, label, amt))
    return rows


def create_db(path: str):
    con = sqlite3.connect(path)
    cur = con.cursor()

    # Drop existing tables to allow re-generation without errors.
    cur.execute("DROP TABLE IF EXISTS maturity_schedule;")
    cur.execute("DROP TABLE IF EXISTS instruments;")

    # ----------------------------------------------------------------
    # Create schema
    # ----------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE instruments (
            id        INTEGER PRIMARY KEY,
            name      TEXT NOT NULL,
            debt_type TEXT NOT NULL CHECK(debt_type IN ('non-recourse', 'recourse'))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE maturity_schedule (
            instrument_id   INTEGER,
            maturity_label  TEXT,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(id)
        );
        """
    )

    # ----------------------------------------------------------------
    # Insert data
    # ----------------------------------------------------------------
    all_instruments: List[Instrument] = NON_RECOURSE_INSTRUMENTS + RECOURSE_INSTRUMENTS
    cur.executemany(
        "INSERT INTO instruments (id, name, debt_type) VALUES (?, ?, ?);",
        all_instruments,
    )

    all_schedule_rows: List[ScheduleRow] = _flatten_schedule(_NR_SCHEDULE_VALUES) + _flatten_schedule(_RC_SCHEDULE_VALUES)
    cur.executemany(
        "INSERT INTO maturity_schedule (instrument_id, maturity_label, amount_millions) VALUES (?, ?, ?);",
        all_schedule_rows,
    )

    con.commit()
    con.close()

#######################################################################
# CLI entry-point                                                    #
#######################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
