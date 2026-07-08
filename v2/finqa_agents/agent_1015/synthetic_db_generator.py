import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Creates a synthetic SQLite database that contains the minimum
    set of data required to answer the question about the total gross
    amount received from the favourable IRS audit in 2010.
    """

    # Remove the database if it already exists to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: audit_settlements
    # Each row represents the outcome of a specific audit settlement.
    # For this task we need the FIN 48 reserve released and the
    # accrued interest related to the 2003-2004 IRS audit that was
    # settled in 2010.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE audit_settlements (
            audit_id                INTEGER PRIMARY KEY,
            description             TEXT,
            fin48_release_thousand  INTEGER,   -- Positive amount released (benefit)
            accrued_interest_thousand INTEGER   -- Positive accrued interest tied to the audit
        );
        """
    )

    # Insert the single relevant audit settlement
    cur.execute(
        """
        INSERT INTO audit_settlements (
            audit_id,
            description,
            fin48_release_thousand,
            accrued_interest_thousand
        ) VALUES (1,
                  '2003-2004 IRS audit favourable settlement recorded in 2010',
                  12356,
                  10591);
        """
    )

    # ------------------------------------------------------------------
    # Table: year_interest_penalties
    # Holds the company-wide net interest & penalties recognised for
    # each fiscal year. For 2010 the figure was a BENEFIT of $9,938k
    # (i.e., -9,938). We store the signed value to preserve accounting
    # semantics; tools can convert to an absolute figure when needed.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE year_interest_penalties (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER,
            net_interest_penalty_thousand INTEGER   -- Signed (+expense / -benefit)
        );
        """
    )

    # Insert 2010 data
    cur.execute(
        """
        INSERT INTO year_interest_penalties (fiscal_year, net_interest_penalty_thousand)
        VALUES (2010, -9938);
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for the audit-benefit task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
