import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a minimal SQLite database that contains the information
    necessary to answer the credit-facility utilisation question.
    The schema purposefully stays simple at this stage (will be expanded
    later in the augmented version)."""

    # If a database already exists at the path, wipe it so the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE credit_facilities (
            facility_id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company                  TEXT NOT NULL,
            description              TEXT,
            total_amount_millions    REAL NOT NULL,   -- committed size in millions
            maturity                 TEXT             -- ISO date string (YYYY-MM-DD)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE letters_of_credit (
            loc_id                       INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id                  INTEGER NOT NULL,
            utilisation_date             TEXT NOT NULL,   -- ISO date string
            amount_outstanding_millions  REAL NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES credit_facilities(facility_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data required for the current task
    # ------------------------------------------------------------------
    # One revolving credit facility for Entergy Texas that matures in Aug-2021
    cur.execute(
        """
        INSERT INTO credit_facilities (company, description, total_amount_millions, maturity)
        VALUES (?, ?, ?, ?);
        """,
        (
            "Entergy Texas",               # company
            "August 2021 Credit Facility", # textual descriptor
            150.0,                          # $150 million commitment
            "2021-08-31",                 # assume end-of-month maturity
        ),
    )
    facility_id = cur.lastrowid

    # Outstanding letters of credit as of 2016-12-31 under this facility
    cur.execute(
        """
        INSERT INTO letters_of_credit (facility_id, utilisation_date, amount_outstanding_millions)
        VALUES (?, ?, ?);
        """,
        (
            facility_id,
            "2016-12-31",
            4.7,  # $4.7 million drawn via LCs
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the Entergy Texas credit-facility scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
