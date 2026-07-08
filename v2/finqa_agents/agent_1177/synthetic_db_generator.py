import argparse
import sqlite3
import os

# Numeric helpers
def _to_float(value_str: str) -> float:
    """Convert a value that may contain $, commas or parentheses to float."""
    cleaned = (
        value_str.replace("$", "")
        .replace(",", "")
        .replace("(", "-")
        .replace(")", "")
        .strip()
    )
    return float(cleaned)


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Other earnings table – holds the breakout of earnings categories by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS other_earnings (
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (category, year)
        );
        """
    )

    # Stock-based compensation costs by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_based_comp (
            year INTEGER PRIMARY KEY,
            cost REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------ Populate other_earnings table ------
    earnings_data = {
        2010: {
            "interest income": "$ 34",
            "royalty income": "58",
            "share of net earnings (loss) of equity affiliates": "45",
            "gain on sale of assets": "8",
            "other": "69",
        },
        2009: {
            "interest income": "$ 28",
            "royalty income": "45",
            "share of net earnings (loss) of equity affiliates": "-5",
            "gain on sale of assets": "36",
            "other": "74",
        },
        2008: {
            "interest income": "$ 26",
            "royalty income": "52",
            "share of net earnings (loss) of equity affiliates": "3",
            "gain on sale of assets": "23",
            "other": "61",
        },
    }

    for year, categories in earnings_data.items():
        for category, amount_str in categories.items():
            cur.execute(
                "INSERT OR REPLACE INTO other_earnings (category, year, amount) VALUES (?,?,?)",
                (category.lower(), year, _to_float(amount_str)),
            )

    # ------ Populate stock_based_comp table ------
    stock_comp_costs = {
        2010: "$ 52",
        2009: "$ 34",
        2008: "$ 33",
    }
    for year, cost_str in stock_comp_costs.items():
        cur.execute(
            "INSERT OR REPLACE INTO stock_based_comp (year, cost) VALUES (?,?)",
            (year, _to_float(cost_str)),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    # Remove existing DB if any to start fresh (makes runs idempotent)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
