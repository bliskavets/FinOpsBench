import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """
    Create a minimal SQLite database that contains the information
    required to answer the question about equity compensation plans.
    The database purposefully only stores the columns needed for the
    current task so that more high-level abstractions can be built on
    top of it later through the tools interface.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table ------------------------------------------------------
    # We keep the column names concise yet meaningful.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_compensation (
            plan_category TEXT PRIMARY KEY,
            shares_outstanding INTEGER,      -- Column (a)
            weighted_avg_ex_price REAL,      -- Column (b)
            securities_remaining INTEGER     -- Column (c)
        );
        """
    )

    # 2. Populate table ----------------------------------------------------
    data = [
        (
            "equity compensation plans approved by security holders",
            15_563_666,   # number of shares of common stock to be issued upon exercise
            9.70,         # weighted-average exercise price
            41_661_517    # number of securities remaining for future issuance
        ),
        (
            "equity compensation plans not approved by security holders",
            None,         # "none" in the disclosure – stored as NULL
            None,
            None
        )
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO equity_compensation (
            plan_category, shares_outstanding, weighted_avg_ex_price, securities_remaining
        ) VALUES (?, ?, ?, ?);
        """,
        data
    )

    conn.commit()
    conn.close()


def main(output_path: str):
    output_path = Path(output_path)
    # Ensure parent directories exist
    if output_path.parent != Path('.'):
        output_path.parent.mkdir(parents=True, exist_ok=True)
    create_database(output_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be created"
    )
    args = parser.parse_args()
    main(args.output)
