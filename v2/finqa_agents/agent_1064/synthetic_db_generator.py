import argparse
import sqlite3
import os

def create_synthetic_finance_db(db_path: str):
    """Create a sqlite database that contains the minimum information
    required to answer the question:

        "What portion of the future minimum lease payments for Entergy
        Louisiana will be used for interest payments?"

    The core idea is to store two numbers inside the database so that a
    solver (or the agent through provided tools later on) can retrieve
    them and compute the desired ratio:
        - total_future_minimum_lease_payments_thousands  = 321_237
        - amount_representing_interest_thousands         = 73_512

    To keep things generic while still realistic we model the data the
    same way it is shown in the original SEC filing excerpt – as part of
    a year-by-year lease payment schedule plus the derived summary rows.
    """

    # Remove existing DB if present to start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    #  Table: lease_payment_schedule
    # ------------------------------------------------------------------
    #  Stores the annual (and summary) minimum lease payment figures
    #  that appear in the disclosure.  The "label" field can contain a
    #  year (e.g. "2009") or a descriptive summary label such as
    #  "total" or "less : amount representing interest".
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE lease_payment_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,          -- year or descriptive row name
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Populate with the rows exactly as presented in the statement
    rows = [
        ("2009", 32452),
        ("2010", 35138),
        ("2011", 50421),
        ("2012", 39067),
        ("2013", 26301),
        ("years thereafter", 137858),
        ("total", 321237),
        ("less : amount representing interest", 73512),
        ("present value of net minimum lease payments", 247725),
    ]

    cur.executemany(
        "INSERT INTO lease_payment_schedule (label, amount_thousands) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance sqlite DB for the Entergy Louisiana lease-payment scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)


if __name__ == "__main__":
    main()
