import argparse
import sqlite3
import os
from random import randint, seed


def create_augmented_db(db_path: str):
    """Create a richer synthetic finance SQLite database.

    The schema now captures multiple debt issues of various classifications.
    Only one of these issues represents the *long-term* debt whose first
    five-year maturities (2009-2013) the question is concerned with.  Extra
    issues and rows are included to make the environment noisier and require
    correct filtering by both *classification* and *year*.
    """
    # Always start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- Schema ----------------------------------------------------------------

    # Table describing every debt issue on record
    cur.execute(
        """
        CREATE TABLE debt_issues (
            issue_id       INTEGER PRIMARY KEY,
            description    TEXT NOT NULL,
            classification TEXT NOT NULL   -- e.g. long_term, lease_obligation, doe_obligation
        );
        """
    )

    # Schedule table that links each maturity to an issue
    cur.execute(
        """
        CREATE TABLE maturity_schedule (
            maturity_id    INTEGER PRIMARY KEY,
            issue_id       INTEGER NOT NULL,
            due_year       INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY(issue_id) REFERENCES debt_issues(issue_id)
        );
        """
    )

    # --- Data ------------------------------------------------------------------

    # Seed RNG so the decoy numbers stay deterministic
    seed(42)

    # 1) The real long-term debt issue
    cur.execute(
        "INSERT INTO debt_issues (issue_id, description, classification) VALUES (?,?,?);",
        (1, "Consolidated Long-Term Debt", "long_term"),
    )

    real_rows = [
        (1, 2009, 516_019),
        (1, 2010, 763_036),
        (1, 2011, 897_367),
        (1, 2012, 3_625_459),
        (1, 2013, 579_461),
    ]
    cur.executemany(
        "INSERT INTO maturity_schedule (issue_id, due_year, amount_thousands) VALUES (?,?,?);",
        real_rows,
    )

    # 2) A lease obligation issue (to be ignored for the answer)
    cur.execute(
        "INSERT INTO debt_issues (issue_id, description, classification) VALUES (?,?,?);",
        (2, "Headquarters Lease Obligation", "lease_obligation"),
    )
    lease_rows = [
        (2, yr, randint(20_000, 120_000)) for yr in range(2009, 2014)
    ]
    cur.executemany(
        "INSERT INTO maturity_schedule (issue_id, due_year, amount_thousands) VALUES (?,?,?);",
        lease_rows,
    )

    # 3) DOE related obligation (noise)
    cur.execute(
        "INSERT INTO debt_issues (issue_id, description, classification) VALUES (?,?,?);",
        (3, "DOE Spent Fuel Obligation", "doe_obligation"),
    )
    doe_rows = [
        (3, yr, randint(10_000, 50_000)) for yr in range(2010, 2016)
    ]
    cur.executemany(
        "INSERT INTO maturity_schedule (issue_id, due_year, amount_thousands) VALUES (?,?,?);",
        doe_rows,
    )

    # 4) Another long-term debt issue, but all maturities fall *after* 2013 so it
    #    must be excluded by a correct solution that respects the five-year
    #    window.
    cur.execute(
        "INSERT INTO debt_issues (issue_id, description, classification) VALUES (?,?,?);",
        (4, "Transmission Expansion Debt", "long_term"),
    )
    future_long_term_rows = [
        (4, yr, randint(200_000, 400_000)) for yr in range(2014, 2020)
    ]
    cur.executemany(
        "INSERT INTO maturity_schedule (issue_id, due_year, amount_thousands) VALUES (?,?,?);",
        future_long_term_rows,
    )

    # 5) Random short-term commercial paper (different classification entirely)
    cur.execute(
        "INSERT INTO debt_issues (issue_id, description, classification) VALUES (?,?,?);",
        (5, "Commercial Paper Program", "short_term"),
    )
    cp_rows = [
        (5, 2009, randint(5_000, 30_000)),
        (5, 2010, randint(5_000, 30_000)),
    ]
    cur.executemany(
        "INSERT INTO maturity_schedule (issue_id, due_year, amount_thousands) VALUES (?,?,?);",
        cp_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
