import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# Synthetic data reflecting the benchmark prices that appear in the original scenario
WTI_PRICES = {
    2011: 95.11,
    2010: 79.61,
    2009: 62.09,
}

OTHER_BENCHMARKS = {
    "western canadian select": {2011: 77.97, 2010: 65.31, 2009: 52.13},
    "aeco natural gas sales index": {2011: 3.68, 2010: 3.89, 2009: 3.49},
}

def build_database(db_path: str = DEFAULT_DB_PATH):
    """Create a SQLite database with synthetic benchmark price data."""
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Create schema
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS benchmark_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                benchmark_name TEXT NOT NULL,
                year INTEGER NOT NULL,
                price REAL NOT NULL,
                UNIQUE(benchmark_name, year)
            );
            """
        )

        # Insert WTI rows
        for year, price in WTI_PRICES.items():
            cur.execute(
                """
                INSERT OR REPLACE INTO benchmark_prices (benchmark_name, year, price)
                VALUES (?, ?, ?)
                """,
                ("wti crude oil", year, price),
            )

        # Insert other benchmark rows (noise / potential traps for agent)
        for bench, yearly_data in OTHER_BENCHMARKS.items():
            for year, price in yearly_data.items():
                cur.execute(
                    """
                    INSERT OR REPLACE INTO benchmark_prices (benchmark_name, year, price)
                    VALUES (?, ?, ?)
                    """,
                    (bench, year, price),
                )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for benchmark prices")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to SQLite DB file to create")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()