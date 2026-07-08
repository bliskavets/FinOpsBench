import argparse
import sqlite3
import os


def create_db(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        # Drop existing table if any for idempotency
        cur.execute("DROP TABLE IF EXISTS cash_flows")
        # Simple table that stores different cash-flow metrics
        cur.execute(
            """
            CREATE TABLE cash_flows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric TEXT NOT NULL,          -- e.g. 'adjusted_consolidated', 'non_tower'
                months INTEGER NOT NULL,       -- number of months in the measurement period (3, 12, etc.)
                period_end TEXT NOT NULL,      -- ISO formatted period end date, e.g. '2006-12-31'
                value INTEGER NOT NULL         -- value in thousands of USD (can be negative)
            )
            """
        )

        # Insert the two rows that are actually needed to answer the question
        rows = [
            (
                'adjusted_consolidated',  # metric
                12,                       # months
                '2006-12-31',             # period_end
                607_928                   # value in thousands USD
            ),
            (
                'non_tower',
                12,
                '2006-12-31',
                -22_614
            ),
        ]
        cur.executemany(
            "INSERT INTO cash_flows (metric, months, period_end, value) VALUES (?, ?, ?, ?)",
            rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
