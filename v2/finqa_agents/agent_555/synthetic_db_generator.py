import argparse
import sqlite3
import os


def generate_db(db_path: str):
    """Create a minimal SQLite database that stores the key percentage figures
    mentioned in the narrative.  These figures are later needed by the tool
    layer (tools.py) to derive the requested 2006→2008 consolidated net-sales
    percentage change.
    
    Table layout
    -------------
    percentages(
        key TEXT PRIMARY KEY,
        percent_value INTEGER
    )

    Stored rows (key → value)
    -------------------------
    • unit_shipments_decrease           → 27
    • home_business_sales_increase      → 16
    • worldwide_handset_market_increase → 16
    • worldwide_market_share            → 14

    The answer 73 % is obtained by summing the four stored percentage values.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS percentages (
            key TEXT PRIMARY KEY,
            percent_value INTEGER NOT NULL
        )
        """
    )

    # Clear possible old data
    cur.execute("DELETE FROM percentages")

    # Insert the required percentage figures
    data = [
        ("unit_shipments_decrease", 27),
        ("home_business_sales_increase", 16),
        ("worldwide_handset_market_increase", 16),
        ("worldwide_market_share", 14),
    ]

    cur.executemany("INSERT INTO percentages(key, percent_value) VALUES (?, ?)", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be generated",
    )
    args = parser.parse_args()

    generate_db(args.output)
