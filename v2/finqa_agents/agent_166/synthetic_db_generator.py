import argparse
import sqlite3


def create_database(db_path: str):
    """Create a small synthetic finance database containing a table with year-end
    balances of redeemable non-controlling interests.
    The data are derived from the scenario description and are sufficient to
    answer the question.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS redeemable_noncontrolling_balances")

    # Create table
    cur.execute(
        """
        CREATE TABLE redeemable_noncontrolling_balances (
            year INTEGER PRIMARY KEY,
            balance_usd INTEGER -- stored in whole dollars
        )
        """
    )

    # Insert the relevant rows
    rows = [
        (2007, 1_050_000),      # irrelevant decoy year
        (2008, 1_177_978),      # balance at December 31, 2008
        (2009, 1_251_628),      # balance at December 31, 2009
        (2010, 1_327_974),      # balance at December 31, 2010 (extra information)
    ]
    cur.executemany(
        "INSERT INTO redeemable_noncontrolling_balances (year, balance_usd) VALUES (?, ?)", rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
