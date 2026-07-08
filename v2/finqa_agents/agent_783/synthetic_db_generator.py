import argparse
import sqlite3
from datetime import date

def create_database(db_path: str):
    """Create a minimal synthetic finance database that stores company balance-sheet style metrics.

    The schema purposefully keeps the data generic so that higher-level abstractions (tools) can
    decide which metrics to pull and how to post-process them.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists to keep the script idempotent when re-run.
    cur.execute("DROP TABLE IF EXISTS balance_sheet_metrics")

    cur.execute(
        """
        CREATE TABLE balance_sheet_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_date TEXT NOT NULL,          -- ISO date string YYYY-MM-DD
            metric_name TEXT NOT NULL,          -- e.g., 'tangible_book_value'
            metric_value REAL NOT NULL,         -- numeric part only, unit given in `unit`
            unit TEXT NOT NULL                  -- description of unit, e.g., 'billion_usd'
        )
        """
    )

    # ---------------------------------------------------------
    # Core facts needed for the question (as of 2009-12-31)
    # ---------------------------------------------------------
    data_needed = [
        ("2009-12-31", "tangible_book_value", 2.2, "billion_usd"),
        ("2009-12-31", "cash_and_cash_equivalents_and_mutual_fund_investments", 1.4, "billion_usd"),
    ]

    # ---------------------------------------------------------
    # Some additional distractor rows (same schema, not needed)
    # ---------------------------------------------------------
    distractors = [
        ("2008-12-31", "tangible_book_value", 1.9, "billion_usd"),
        ("2008-12-31", "cash_and_cash_equivalents_and_mutual_fund_investments", 1.2, "billion_usd"),
        ("2009-12-31", "total_assets", 4.7, "billion_usd"),
        ("2009-12-31", "total_liabilities", 1.8, "billion_usd"),
    ]

    cur.executemany(
        "INSERT INTO balance_sheet_metrics (metric_date, metric_name, metric_value, unit) VALUES (?, ?, ?, ?)",
        data_needed + distractors,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be saved.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()