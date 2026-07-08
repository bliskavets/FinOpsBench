import argparse
import sqlite3
import os


def create_db(db_path: str):
    """Create a synthetic finance sqlite database that contains only the information
    needed to answer the question about EOG's valuation allowance roll-forward.
    """
    # Remove existing file to start fresh (useful for repeated runs in CI)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table modelling the roll-forward schedule for valuation allowances
    cur.execute(
        """
        CREATE TABLE valuation_allowances_rollforward (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year       INTEGER NOT NULL,          -- e.g. 2017
            beginning_balance INTEGER NOT NULL,          -- balance at start of year (in thousands)
            increase_amount   INTEGER NOT NULL,          -- increase (1)
            decrease_amount   INTEGER NOT NULL,          -- decrease (2)  (store as positive value)
            other_adjustments INTEGER NOT NULL,          -- other (3)
            ending_balance    INTEGER NOT NULL           -- ending balance
        );
        """
    )

    # Insert the exact figures from the provided table (values are already in thousands).
    rows = [
        (2017, 383_221, 67_333, 13_687, 29_554, 466_421),  # 2017
        (2016, 506_127, 37_221, 12_667, -147_460, 383_221),  # 2016
        (2015, 463_018, 146_602, 4_315, -99_178, 506_127),  # 2015
    ]

    cur.executemany(
        """
        INSERT INTO valuation_allowances_rollforward (
            fiscal_year,
            beginning_balance,
            increase_amount,
            decrease_amount,
            other_adjustments,
            ending_balance
        ) VALUES (?,?,?,?,?,?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for EOG roll-forward example")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)
