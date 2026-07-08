import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (baseline version).

The schema models credit-facility utilisation at specific reporting dates.  Only the
information required to answer the question for the System Energy Nuclear Fuel
Company ("SENFC") variable-interest-entity ("VIE") facility is stored.  A single
extra, unrelated facility is added so that the database is not trivial while still
keeping the path to the answer straightforward.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

CREATE_FACILITIES_SQL = """
CREATE TABLE IF NOT EXISTS credit_facilities (
    id                INTEGER PRIMARY KEY,
    facility_name     TEXT    NOT NULL,
    borrower          TEXT    NOT NULL,
    commitment_musd   REAL    NOT NULL,   -- total committed size (millions USD)
    maturity_date     TEXT    NOT NULL    -- ISO date string (YYYY-MM-DD)
);
"""

CREATE_UTILISATION_SQL = """
CREATE TABLE IF NOT EXISTS facility_utilisation (
    id                    INTEGER PRIMARY KEY,
    facility_id           INTEGER NOT NULL,
    as_of_date            TEXT    NOT NULL,   -- ISO date string (YYYY-MM-DD)
    letters_of_credit_musd REAL   NOT NULL,   -- outstanding L/Cs (millions USD)
    loans_outstanding_musd REAL   NOT NULL,   -- drawn loans (millions USD)
    FOREIGN KEY (facility_id) REFERENCES credit_facilities(id)
);
"""

# ---------------------------------------------------------------------------
# Synthetic data to be inserted
# ---------------------------------------------------------------------------

FACILITIES = [
    # The facility that matters for the task.
    {
        "id": 1,
        "facility_name": "Nuclear Fuel Company VIE Credit Facility",
        "borrower": "System Energy Nuclear Fuel Company VIE",
        "commitment_musd": 120.0,
        "maturity_date": "2019-05-31",
    },
    # An extra facility to ensure the DB is not degenerate.
    {
        "id": 2,
        "facility_name": "Revolving Credit Facility – Corporate",
        "borrower": "System Energy Resources, Inc.",
        "commitment_musd": 500.0,
        "maturity_date": "2022-09-30",
    },
]

UTILISATION_ROWS = [
    # Utilisation for the relevant facility at the reporting date in the question.
    {
        "facility_id": 1,
        "as_of_date": "2017-12-31",
        "letters_of_credit_musd": 17.8,
        "loans_outstanding_musd": 50.0,
    },
    # Noise: utilisation snapshots for other dates and/or facilities.
    {
        "facility_id": 1,
        "as_of_date": "2016-12-31",
        "letters_of_credit_musd": 12.0,
        "loans_outstanding_musd": 40.0,
    },
    {
        "facility_id": 2,
        "as_of_date": "2017-12-31",
        "letters_of_credit_musd": 0.0,
        "loans_outstanding_musd": 100.0,
    },
]

# ---------------------------------------------------------------------------
# Main generator logic
# ---------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    """Creates the SQLite database and populates it with synthetic data."""
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Create schema
    cur.executescript(CREATE_FACILITIES_SQL)
    cur.executescript(CREATE_UTILISATION_SQL)

    # Populate tables
    cur.executemany(
        """
        INSERT INTO credit_facilities (id, facility_name, borrower, commitment_musd, maturity_date)
        VALUES (:id, :facility_name, :borrower, :commitment_musd, :maturity_date)
        """,
        FACILITIES,
    )

    cur.executemany(
        """
        INSERT INTO facility_utilisation (facility_id, as_of_date, letters_of_credit_musd, loans_outstanding_musd)
        VALUES (:facility_id, :as_of_date, :letters_of_credit_musd, :loans_outstanding_musd)
        """,
        UTILISATION_ROWS,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
