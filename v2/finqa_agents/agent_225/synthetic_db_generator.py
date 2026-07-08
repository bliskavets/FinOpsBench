import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal sqlite database holding tax-related metrics that are
    needed to answer the question about interest, penalties and UTB. The
    database purposefully stores each numeric figure as a separate row to make
    the retrieval path rely on both a metric name and a date (this will become
    handy for building multi-hop tool calls later)."""

    # Remove existing file so that repeated runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A very small, yet generic schema – wide enough to be augmented later
    cur.execute(
        """
        CREATE TABLE tax_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,          -- e.g. interest_penalties_gross
            metric_date TEXT NOT NULL,     -- ISO date string, e.g. 2007-01-01
            value REAL NOT NULL            -- value in millions USD
        );
        """
    )

    # Core numbers distilled from the narrative / table
    rows = [
        # Interest & penalties (gross basis)
        ("interest_penalties_gross", "2007-01-01", 65),
        ("interest_penalties_gross", "2007-12-31", 69),
        # Net UTB impacting the effective tax rate
        ("net_utb_effective_tax_rate", "2007-01-01", 261),
        ("net_utb_effective_tax_rate", "2007-12-31", 334),
        # Gross UTB balances (not needed for the final answer yet, but useful for later complexity)
        ("gross_utb_balance", "2007-01-01", 691),
        ("gross_utb_balance", "2007-12-31", 680),
    ]

    cur.executemany(
        "INSERT INTO tax_metrics (metric, metric_date, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the UTB question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    create_database(args.output)
