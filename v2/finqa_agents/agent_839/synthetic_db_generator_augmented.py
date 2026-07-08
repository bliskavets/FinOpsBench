import argparse
import sqlite3
from pathlib import Path
import random

"""synthetic_db_generator_augmented.py

Creates a more elaborate SQLite database than the minimal version.  
The schema is designed so that an agent must first identify the *default* debt
repayment schedule and then, using that schedule identifier, locate the
repayment amounts for the relevant years.  Additional schedules and unrelated
information are inserted to increase the search space and potential for
confusion.

Database file (default name: synthetic_finance.db) contains the following core
tables:

1. schedules
   - id            INTEGER PRIMARY KEY
   - name          TEXT UNIQUE            -- human-readable schedule name
   - is_default    INTEGER                -- 1 if this is the main schedule
   - description   TEXT                   -- free-form text

2. repayments
   - schedule_id   INTEGER                -- FK → schedules.id
   - year          TEXT                   -- e.g. "2008", "thereafter"
   - amount        INTEGER                -- principal repayment in whole dollars
   PRIMARY KEY (schedule_id, year)

3. credit_ratings (distraction table; never used to answer the question)
   - id            INTEGER PRIMARY KEY
   - agency        TEXT
   - rating        TEXT
   - outlook       TEXT

The *default* schedule holds the figures from the scenario; two additional
schedules with random values are inserted to mislead naïve approaches.
"""

# --------------------------------------------------------------------------------------
# Helper data
# --------------------------------------------------------------------------------------
SCENARIO_REPAYMENTS = [
    ("2008", 526_768),
    ("2009", 478_269),
    ("2010", 778_320),
    ("2011", 1_071_195),
    ("2012", 609_546),
    ("thereafter", 5_473_734),
]

# Generate some fake repayments for decoy schedules
random.seed(7)
DECOY_YEARS = ["2008", "2009", "2010", "2011", "2012", "thereafter"]


def _make_fake_repayments():
    """Return a list [(year, amount), ...] mimicking the structure of SCENARIO_REPAYMENTS."""
    values = []
    for yr in DECOY_YEARS:
        # Random amounts roughly in the same order of magnitude but unrelated to true data
        base = random.randint(200_000, 2_000_000)
        values.append((yr, base))
    return values


# --------------------------------------------------------------------------------------
# Database creation logic
# --------------------------------------------------------------------------------------

def create_database(db_path: str = "synthetic_finance.db") -> None:
    """Build the augmented SQLite database."""
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any pre-existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS credit_ratings;
        DROP TABLE IF EXISTS repayments;
        DROP TABLE IF EXISTS schedules;
        """
    )

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE schedules (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            is_default  INTEGER NOT NULL DEFAULT 0,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE repayments (
            schedule_id INTEGER NOT NULL,
            year        TEXT NOT NULL,
            amount      INTEGER NOT NULL,
            PRIMARY KEY (schedule_id, year),
            FOREIGN KEY (schedule_id) REFERENCES schedules(id)
        )
        """
    )

    # Distraction / noise table – never used by correct solution
    cur.execute(
        """
        CREATE TABLE credit_ratings (
            id       INTEGER PRIMARY KEY,
            agency   TEXT,
            rating   TEXT,
            outlook  TEXT
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert schedules
    # ------------------------------------------------------------------
    schedules_to_insert = [
        ("ConsolidatedDebtSchedule", 1, "Principal repayments for the consolidated Vornado debt obligations"),
        ("JointVenturesDebtSchedule", 0, "Debt amortization for joint-venture related borrowings"),
        ("LegacyMortgages", 0, "Old mortgage notes predating the current capital structure"),
    ]

    cur.executemany(
        "INSERT INTO schedules (name, is_default, description) VALUES (?, ?, ?)",
        schedules_to_insert,
    )

    # Fetch schedule IDs
    cur.execute("SELECT id, name FROM schedules")
    id_by_name = {name: _id for _id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert repayment data
    # ------------------------------------------------------------------
    # True schedule
    default_id = id_by_name["ConsolidatedDebtSchedule"]
    cur.executemany(
        "INSERT INTO repayments (schedule_id, year, amount) VALUES (?, ?, ?)",
        [(default_id, yr, amt) for yr, amt in SCENARIO_REPAYMENTS],
    )

    # Decoy schedule 1
    decoy1_id = id_by_name["JointVenturesDebtSchedule"]
    fake1 = _make_fake_repayments()
    cur.executemany(
        "INSERT INTO repayments (schedule_id, year, amount) VALUES (?, ?, ?)",
        [(decoy1_id, yr, amt) for yr, amt in fake1],
    )

    # Decoy schedule 2
    decoy2_id = id_by_name["LegacyMortgages"]
    fake2 = _make_fake_repayments()
    cur.executemany(
        "INSERT INTO repayments (schedule_id, year, amount) VALUES (?, ?, ?)",
        [(decoy2_id, yr, amt) for yr, amt in fake2],
    )

    # ------------------------------------------------------------------
    # Insert some irrelevant credit rating rows to increase noise
    # ------------------------------------------------------------------
    ratings_rows = [
        ("Moody's", "A3", "Stable"),
        ("S&P", "BBB+", "Positive"),
        ("Fitch", "A-", "Stable"),
    ]
    cur.executemany(
        "INSERT INTO credit_ratings (agency, rating, outlook) VALUES (?, ?, ?)",
        ratings_rows,
    )

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------
# Entry-point
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic database for the Vornado repayment scenario.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be created/overwritten.",
    )
    args = parser.parse_args()
    create_database(args.output)
