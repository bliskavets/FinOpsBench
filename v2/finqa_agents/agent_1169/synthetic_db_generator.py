import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a minimal SQLite database containing the information
    required to answer the question: How many more trading days had gains
    than losses during 2009? """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency when re-running
    cur.execute("DROP TABLE IF EXISTS daily_market_risk_summary;")

    # Create a simple table holding gain / loss day counts per year
    cur.execute(
        """
        CREATE TABLE daily_market_risk_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            gain_days INTEGER NOT NULL,
            loss_days INTEGER NOT NULL,
            total_trading_days INTEGER NOT NULL
        );
        """
    )

    # Insert the row for the year 2009 as provided in the scenario
    # 227 gain days, 34 loss days out of 261 trading days
    cur.execute(
        """
        INSERT INTO daily_market_risk_summary (year, gain_days, loss_days, total_trading_days)
        VALUES (2009, 227, 34, 261);
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for market-risk question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()