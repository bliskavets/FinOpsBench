import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -----------------------------------------------------------------------------
# This script creates a SQLite database that contains only the information
# needed to solve the task:
#     "What is the percentage of fully-insured memberships among the total
#      commercial medical membership?"
#
# A single table `commercial_medical_membership` is created with the member
# counts for each "membership_type" (fully-insured, aso, total).  The row
# labelled "total" holds the totals for every category so the percentage can
# be computed by comparing the `commercial_medical_membership` figures of the
# "fully-insured" and "total" rows.
# -----------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS commercial_medical_membership;")

    # Create table
    cur.execute(
        """
        CREATE TABLE commercial_medical_membership (
            membership_type TEXT PRIMARY KEY,
            smart_plans_and_other_consumer INTEGER,
            other_commercial_membership    INTEGER,
            commercial_medical_membership  INTEGER
        );
        """
    )

    # Insert the figures exactly as they appear in the scenario table
    rows = [
        (
            "fully_insured",
            392_500,   # smart plans & other consumer membership
            1_586_300, # other commercial membership
            1_978_800  # commercial medical membership
        ),
        (
            "aso",
            277_500,
            1_364_500,
            1_642_000
        ),
        (
            "total",
            670_000,
            2_950_800,
            3_620_800
        ),
    ]

    cur.executemany(
        """
        INSERT INTO commercial_medical_membership VALUES (?,?,?,?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database should be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()