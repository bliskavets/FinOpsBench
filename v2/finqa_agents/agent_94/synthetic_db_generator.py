import argparse
import os
import sqlite3

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# Creates a minimal SQLite database that contains just enough structured
# information to compute the amount of the first installment of the
# $1.9 billion 2015 term-loan facility (1.25 % payable 27-Jun-2016).
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection) -> None:
    """Create tables needed for the loan-facility scenario."""
    cursor = conn.cursor()

    # Table holding high-level details of each loan facility.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_facilities (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name     TEXT    NOT NULL,
            facility_year     INTEGER NOT NULL,
            principal_billion REAL    NOT NULL
        );
        """
    )

    # Table holding installment schedule (percentage-based) for each loan.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_installments (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            loan_id          INTEGER NOT NULL,
            installment_order INTEGER NOT NULL,   -- 1 = first, 2 = second, …
            percentage       REAL    NOT NULL,    -- percent of principal
            due_date         TEXT    NOT NULL,    -- ISO-8601 date
            description      TEXT,
            FOREIGN KEY (loan_id) REFERENCES loan_facilities(id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the specific synthetic rows required for the task."""
    cursor = conn.cursor()

    # Insert the 2015 term-loan facility (principal already expressed in billions).
    cursor.execute(
        """INSERT INTO loan_facilities (facility_name, facility_year, principal_billion)
            VALUES (?, ?, ?);""",
        (
            "2015 Term Loan Facility",  # facility_name
            2015,                        # facility_year
            1.9,                         # principal in billions USD
        ),
    )
    loan_id = cursor.lastrowid

    # Insert the first annual installment row (1.25 % due 27-Jun-2016).
    cursor.execute(
        """INSERT INTO loan_installments
               (loan_id, installment_order, percentage, due_date, description)
            VALUES (?, ?, ?, ?, ?);""",
        (
            loan_id,          # FK to loan_facilities
            1,                # first installment
            1.25,             # 1.25 percent of principal
            "2016-06-27",    # due date (ISO-8601)
            "First annual installment (1.25% of principal)",
        ),
    )

    conn.commit()


def build_database(db_path: str) -> None:
    """Create and populate the SQLite database at *db_path*."""
    # Ensure the directory exists
    if os.path.dirname(db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Delete any pre-existing file to start cleanly
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main() -> None:  # noqa: D401
    """CLI entry-point: generate the synthetic finance database."""
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for finance Q&A task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
