import argparse
import sqlite3

"""
Synthetic database generator for the initial environment.

The question we have to answer is:
    "What is the net change in the balance of accumulated other comprehensive loss from 2008 to 2009?"

For this initial version, the only information needed is the beginning and ending
balances for the contract type "interest rate swaps" for the years 2008 and 2009.

We model this with a single table `aoci_balances` that stores, for every contract
category, its balances for 2009 and 2008.  The agent-facing tools will expose
just the information required (they will live in `tools.py`).

Schema:
    aoci_balances(
        contract_type   TEXT PRIMARY KEY,
        balance_2009    INTEGER,   -- value in thousands, positive for loss
        balance_2008    INTEGER    -- value in thousands, positive for loss
    )
"""

def generate_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists to keep generation idempotent
    cur.execute("DROP TABLE IF EXISTS aoci_balances;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE aoci_balances (
            contract_type TEXT PRIMARY KEY,
            balance_2009  INTEGER NOT NULL,
            balance_2008  INTEGER NOT NULL
        );
        """
    )

    # Insert the single row needed for the scenario
    cur.execute(
        """
        INSERT INTO aoci_balances (contract_type, balance_2009, balance_2008)
        VALUES (?, ?, ?);
        """,
        (
            "interest rate swaps",  # contract_type
            13053,                  # balance for 2009 in thousands
            18874                   # balance for 2008 in thousands
        )
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the initial environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
