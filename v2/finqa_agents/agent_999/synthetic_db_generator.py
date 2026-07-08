import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a synthetic finance SQLite database with the minimal schema needed
    to answer the question about equity compensation plans.
    """
    # Remove an existing database so we always start from a clean state
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table storing equity compensation plan information
    cur.execute(
        """
        CREATE TABLE equity_compensation_plan_info (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_category   TEXT NOT NULL,
            outstanding     INTEGER NOT NULL,  -- number of securities to be issued upon exercise
            remaining       INTEGER NOT NULL,  -- number of securities remaining available for future issuance
            weighted_avg_price REAL            -- weighted-average exercise price (nullable)
        );
        """
    )

    # Insert the rows relevant to the scenario
    rows = [
        (
            "equity compensation plans approved by security holders",
            2_956_907,   # outstanding
            2_786_760,   # remaining
            35.01        # weighted-average price
        ),
        (
            "equity compensation plans not approved by security holders",
            2_014,       # outstanding (placeholder synthetic value)
            2_014,       # remaining (placeholder synthetic value)
            None         # no price available
        ),
        # The total row is not strictly necessary for computation, but included for realism.
        (
            "total",
            2_956_907,
            2_786_760,
            35.01
        ),
    ]

    cur.executemany(
        """
        INSERT INTO equity_compensation_plan_info (
            plan_category, outstanding, remaining, weighted_avg_price
        ) VALUES (?,?,?,?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the equity compensation scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
