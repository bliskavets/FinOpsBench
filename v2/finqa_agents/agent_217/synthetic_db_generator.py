import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite database that stores share-count information needed
    to calculate dilution percentages for various fiscal years.
    The schema is deliberately minimal for the initial environment:
        eps_shares(
            fiscal_year INTEGER PRIMARY KEY,
            avg_common_shares_outstanding INTEGER,
            dilutive_share_equiv_from_sb_plans INTEGER,
            avg_common_and_equiv_shares_outstanding_diluted INTEGER
        )
    All share counts are stored in thousands, mirroring the source table.
    """

    # Remove any pre-existing DB so that reruns always start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single table required for the calculation
    cur.execute(
        """
        CREATE TABLE eps_shares (
            fiscal_year INTEGER PRIMARY KEY,
            avg_common_shares_outstanding INTEGER,
            dilutive_share_equiv_from_sb_plans INTEGER,
            avg_common_and_equiv_shares_outstanding_diluted INTEGER
        );
        """
    )

    # Insert the synthetic data (values are in thousands of shares)
    data = [
        (2016, 212_702, 4_834, 217_536),
        (2015, 202_537, 4_972, 207_509),
        (2014, 193_299, 4_410, 197_709),
    ]

    cur.executemany(
        """
        INSERT INTO eps_shares (
            fiscal_year,
            avg_common_shares_outstanding,
            dilutive_share_equiv_from_sb_plans,
            avg_common_and_equiv_shares_outstanding_diluted
        ) VALUES (?, ?, ?, ?);
        """,
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic EPS share database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()