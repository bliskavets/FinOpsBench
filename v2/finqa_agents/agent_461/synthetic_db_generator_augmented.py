import argparse
import sqlite3

"""synthetic_db_generator_augmented.py

This script generates a richer, more convoluted SQLite database than the
minimal version.  It purposefully splits the information needed to answer the
question across multiple tables and sprinkles in unrelated—but plausible—
financial data meant to distract a naïve agent.

Schema overview
---------------
1. funded_contributions
   • year INTEGER
   • amount REAL            -- cash contributions to funded plans (USD millions)

2. unfunded_payments
   • year INTEGER
   • amount REAL            -- benefit payments for unfunded plans (USD millions)

3. misc_cash_flows (decoy table)
   • year INTEGER
   • flow_type TEXT         -- e.g., "capital_expenditures", "share_buybacks", etc.
   • amount REAL            -- random amounts; irrelevant to the task

The answer requires summing the funded and unfunded amounts *per year* and
then calculating the percentage increase 2012 → 2013.  All other rows and the
entire misc_cash_flows table serve only to increase search space.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS funded_contributions (
            year   INTEGER NOT NULL,
            amount REAL    NOT NULL,
            PRIMARY KEY (year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unfunded_payments (
            year   INTEGER NOT NULL,
            amount REAL    NOT NULL,
            PRIMARY KEY (year)
        );
        """
    )

    # A completely irrelevant table meant to act as a distraction
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS misc_cash_flows (
            year      INTEGER NOT NULL,
            flow_type TEXT    NOT NULL,
            amount    REAL    NOT NULL,
            PRIMARY KEY (year, flow_type)
        );
        """
    )
    conn.commit()


def _populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --------------------------------------------------
    # Core data – funded plan contributions (USD million)
    # --------------------------------------------------
    funded_rows = [
        (2011, 55.0),   # noise
        (2012, 60.0),
        (2013, 250.8),
        (2014, 180.0),  # noise
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO funded_contributions (year, amount) VALUES (?, ?);",
        funded_rows,
    )

    # --------------------------------------------------
    # Core data – unfunded-plan benefit payments (USD million)
    # --------------------------------------------------
    unfunded_rows = [
        (2011, 14.1),   # noise
        (2012, 16.4),
        (2013, 50.0),
        (2014, 22.0),   # noise
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO unfunded_payments (year, amount) VALUES (?, ?);",
        unfunded_rows,
    )

    # --------------------------------------------------
    # Decoy data – totally unrelated cash-flow figures
    # --------------------------------------------------
    misc_rows = [
        (2011, "capital_expenditures", 400.0),
        (2012, "capital_expenditures", 450.0),
        (2013, "capital_expenditures", 420.0),
        (2013, "share_buybacks", 200.0),
        (2012, "acquisitions", 150.0),
        (2014, "dividends", 180.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO misc_cash_flows (year, flow_type, amount) VALUES (?, ?, ?);",
        misc_rows,
    )

    conn.commit()

###############################################################################
# Entrypoint                                                                  #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with distractors."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
