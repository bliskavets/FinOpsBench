import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script generates a *richer* SQLite database than the minimal version
created in step-2.  The goal is to increase the complexity of the storage
layer so that the agent has to navigate indirections (through views / JOINs
exposed by tools in the next steps) in order to obtain the figures that are
relevant for answering the question.

Schema
======
1. interest_rates
   - rate_id      INTEGER  PK AUTOINCREMENT
   - year         INTEGER  NOT NULL
   - rate_type    TEXT     NOT NULL   -- e.g. "risk_free", "prime", ...
   - rate_value   REAL     NOT NULL   -- stored as percentage points (1.07 → 1.07%)
   - published_on TEXT     NOT NULL   -- ISO date string for additional noise

   A UNIQUE(year, rate_type) constraint prevents duplicate inserts.

2. economic_reports               (noise table, only for realism)
   - report_id     INTEGER PK AUTOINCREMENT
   - year          INTEGER NOT NULL
   - title         TEXT    NOT NULL
   - released_on   TEXT    NOT NULL   -- ISO date

3. interest_rate_reports          (junction table)
   - report_id     INTEGER  FK → economic_reports.report_id
   - rate_id       INTEGER  FK → interest_rates.rate_id

   Each rate appears in one (possibly many) report(s). The presence of this
   table means that, to obtain a rate, an agent could first fetch the report
   for a year and then follow the link to the rate.

4. rate_aliases                   (synonyms for rate_type)
   - alias         TEXT  PRIMARY KEY
   - canonical     TEXT  NOT NULL  -- e.g. "risk_free" ← "risk-free interest rate"

Populated Data
==============
• We populate *actual* figures for the risk-free rate for 2014-2016 taken
  from the scenario (1.18, 1.07, 1.15) so that the final answer remains
  unchanged.
• We insert *distractor* rows for additional years (2011-2019) and for other
  rate types such as prime and discount rates.  Values are generated
  randomly within plausible boundaries to create additional noise.
• We create economic reports that reference **all** the rates (signal &
  noise alike) to lengthen traversal chains.
• Several aliases are introduced for the same canonical rate_type to
  encourage the need for an alias-resolution step.
"""

# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------

RISK_FREE_DATA = {
    2014: 1.18,
    2015: 1.07,
    2016: 1.15,
}

OTHER_RATE_TYPES = [
    "prime",       # US Prime rate (dummy numbers)
    "discount",    # Fed Discount rate (dummy numbers)
    "libor",       # LIBOR 3m (dummy numbers)
]

YEARS_EXTENDED = list(range(2011, 2020))  # 2011-2019 inclusive

DB_NAME_DEFAULT = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Data generation utilities
# ---------------------------------------------------------------------------

def random_date_in_year(year: int) -> str:
    """Return a random ISO date within the specified calendar year."""
    start = date(year, 1, 1).toordinal()
    end = date(year, 12, 31).toordinal()
    return date.fromordinal(random.randint(start, end)).isoformat()


def generate_noise_rate(year: int) -> float:
    """Generate a random (yet plausible) percentage value for distractor rates."""
    return round(random.uniform(0.5, 5.0), 2)  # e.g. 0.73 – 4.89 %


# ---------------------------------------------------------------------------
# Core – database creation
# ---------------------------------------------------------------------------

def create_database(db_path: Path):
    # Ensure parent directory exists so that sqlite can write the file
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop existing artefacts for idempotency ------------------------------------------------
        cur.executescript(
            """
            DROP TABLE IF EXISTS interest_rate_reports;
            DROP TABLE IF EXISTS economic_reports;
            DROP TABLE IF EXISTS interest_rates;
            DROP TABLE IF EXISTS rate_aliases;
            """
        )

        # Create schema -------------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE interest_rates (
                rate_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                year         INTEGER NOT NULL,
                rate_type    TEXT    NOT NULL,
                rate_value   REAL    NOT NULL,
                published_on TEXT    NOT NULL,
                UNIQUE(year, rate_type)
            );

            CREATE TABLE economic_reports (
                report_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                year         INTEGER NOT NULL,
                title        TEXT    NOT NULL,
                released_on  TEXT    NOT NULL
            );

            CREATE TABLE interest_rate_reports (
                report_id INTEGER NOT NULL,
                rate_id   INTEGER NOT NULL,
                FOREIGN KEY (report_id) REFERENCES economic_reports(report_id),
                FOREIGN KEY (rate_id)   REFERENCES interest_rates(rate_id)
            );

            CREATE TABLE rate_aliases (
                alias      TEXT PRIMARY KEY,
                canonical  TEXT NOT NULL
            );
            """
        )

        # Populate rate_aliases -----------------------------------------------------------------
        aliases = [
            ("risk-free interest rate", "risk_free"),
            ("risk free rate", "risk_free"),
            ("risk_free", "risk_free"),
            ("prime rate", "prime"),
            ("discount rate", "discount"),
            ("libor", "libor"),
        ]
        cur.executemany("INSERT INTO rate_aliases(alias, canonical) VALUES (?, ?)", aliases)

        # Populate interest_rates ---------------------------------------------------------------
        for year in YEARS_EXTENDED:
            # 1) risk-free – real data for 2014-2016 else random noise
            if year in RISK_FREE_DATA:
                rf_value = RISK_FREE_DATA[year]
            else:
                rf_value = generate_noise_rate(year)

            cur.execute(
                "INSERT INTO interest_rates(year, rate_type, rate_value, published_on) "
                "VALUES (?, ?, ?, ?)",
                (year, "risk_free", rf_value, random_date_in_year(year)),
            )

            # 2) Other rate types (all noise)
            for rtype in OTHER_RATE_TYPES:
                cur.execute(
                    "INSERT INTO interest_rates(year, rate_type, rate_value, published_on) "
                    "VALUES (?, ?, ?, ?)",
                    (year, rtype, generate_noise_rate(year), random_date_in_year(year)),
                )

        # Populate economic_reports -------------------------------------------------------------
        for year in YEARS_EXTENDED:
            title = f"Annual Economic Report {year}"
            cur.execute(
                "INSERT INTO economic_reports(year, title, released_on) VALUES (?, ?, ?)",
                (year, title, random_date_in_year(year)),
            )
            report_id = cur.lastrowid

            # Link *all* rates for this year to the report (signal & noise alike)
            cur.execute(
                "SELECT rate_id FROM interest_rates WHERE year = ?", (year,)
            )
            for (rate_id,) in cur.fetchall():
                cur.execute(
                    "INSERT INTO interest_rate_reports(report_id, rate_id) VALUES (?, ?)",
                    (report_id, rate_id),
                )

        # Commit all inserts --------------------------------------------------------------------
        conn.commit()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the agent-benchmark task."
    )
    parser.add_argument(
        "--output",
        default=DB_NAME_DEFAULT,
        help=f"Path where the SQLite database will be created (default: {DB_NAME_DEFAULT})",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)
    print("Augmented synthetic database successfully created at", db_path.absolute())


if __name__ == "__main__":
    main()
