import argparse
import sqlite3

"""
This script creates a miniature synthetic SQLite database that mirrors the
portion of the scenario data necessary to answer the question
"What is the average tax benefit, in millions?".

Schema (very small, only what is required now):
--------------------------------------------------------------------
stock_compensation_metrics
    id INTEGER PRIMARY KEY AUTOINCREMENT
    metric TEXT              -- e.g. "tax_benefit", "rsus", etc.
    year  INTEGER            -- calendar year (2007-2009 in this dataset)
    value REAL               -- numeric amount in millions
--------------------------------------------------------------------

The three rows that matter for the current task are the entries where
metric = "tax_benefit" for the years 2009, 2008, 2007.  For completeness
and to make the database look realistic we additionally load rows for
all other metrics that appeared in the original table, but the future
agent will have to figure out which subset to use.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE stock_compensation_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Source numbers from the scenario's markdown table, transferred verbatim
    rows = [
        ("rsus", 2009, 124), ("rsus", 2008, 132), ("rsus", 2007, 109),
        ("performance_plans", 2009, 60), ("performance_plans", 2008, 67), ("performance_plans", 2007, 54),
        ("stock_options", 2009, 21), ("stock_options", 2008, 24), ("stock_options", 2007, 22),
        ("employee_stock_purchase_plans", 2009, 4), ("employee_stock_purchase_plans", 2008, 3), ("employee_stock_purchase_plans", 2007, 3),
        ("total_stock_based_comp_exp", 2009, 209), ("total_stock_based_comp_exp", 2008, 226), ("total_stock_based_comp_exp", 2007, 188),
        # Our target metric
        ("tax_benefit", 2009, 68), ("tax_benefit", 2008, 82), ("tax_benefit", 2007, 64),
        ("comp_expense_net_of_tax", 2009, 141), ("comp_expense_net_of_tax", 2008, 144), ("comp_expense_net_of_tax", 2007, 124),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO stock_compensation_metrics(metric, year, value) VALUES(?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be written.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
