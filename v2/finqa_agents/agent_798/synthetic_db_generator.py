import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Finance DB generator
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the
# information required to answer the question:
# "What will be the balance of long-term debt after 1 year assuming that
# everything is paid as planned and no additional debt is raised?"
#
# The database models the contractual obligation schedule that is present in the
# original scenario.  Only one table – contractual_obligations – is required for
# the initial (non-augmented) setting.  Each row corresponds to one obligation
# category (long-term debt, operating leases, …) and stores the total amount as
# well as the time-bucketed amounts that are scheduled to be paid.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            total INTEGER NOT NULL,              -- amount in thousands of USD
            less_than_1_year INTEGER NOT NULL,
            years_1_3 INTEGER NOT NULL,
            years_3_5 INTEGER NOT NULL,
            more_than_5_years INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # values are taken from the scenario table (already expressed in thousands)
    data_rows = [
        (
            "long-term debt", 6424582, 619373, 1248463, 3002931, 1553815
        ),
        (
            "operating leases", 131791, 15204, 28973, 26504, 61110
        ),
        (
            "ship construction contracts", 6138219, 1016892, 1363215, 1141212, 2616900
        ),
        (
            "port facilities", 138308, 30509, 43388, 23316, 41095
        ),
        (
            "interest", 947967, 218150, 376566, 203099, 150152
        ),
        (
            "other", 168678, 54800, 73653, 23870, 16355
        ),
        (
            "total", 13949545, 1954928, 3134258, 4420932, 4439427
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO contractual_obligations (
            category, total, less_than_1_year, years_1_3, years_3_5, more_than_5_years
        ) VALUES (?,?,?,?,?,?)
        """,
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
