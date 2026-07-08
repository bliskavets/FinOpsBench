import argparse
import sqlite3

# Numeric data extracted from the markdown-like table in the scenario description.
FINANCIAL_ROWS = [
    # (category, year, amount)
    ("cost_of_sales", 2019, 20628),
    ("cost_of_sales", 2018, 18733),
    ("cost_of_sales", 2017, 12569),

    ("research_and_development", 2019, 75305),
    ("research_and_development", 2018, 81444),
    ("research_and_development", 2017, 51258),

    ("selling_marketing_general_and_administrative", 2019, 51829),
    ("selling_marketing_general_and_administrative", 2018, 50988),
    ("selling_marketing_general_and_administrative", 2017, 40361),

    ("special_charges", 2019, 2538),
    ("special_charges", 2018, 2014),
    ("special_charges", 2017, 2014),

    ("total_stock_based_compensation_expense", 2019, 150300),
    ("total_stock_based_compensation_expense", 2018, 151165),
    ("total_stock_based_compensation_expense", 2017, 104188),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Simple schema sufficient for the current task
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            UNIQUE(category, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO financials (category, year, amount) VALUES (?, ?, ?);",
        FINANCIAL_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()