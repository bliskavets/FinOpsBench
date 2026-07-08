import argparse
import sqlite3

"""
This script creates a small SQLite database that contains exactly the
information necessary to compute the average proceeds from sales of
property and equipment for the years 2015-2017.

Schema:
    financial_metrics(
        id    INTEGER PRIMARY KEY,
        name  TEXT UNIQUE NOT NULL
    )

    financial_values(
        metric_id INTEGER NOT NULL,
        year      INTEGER NOT NULL,
        value     REAL    NOT NULL,
        FOREIGN KEY(metric_id) REFERENCES financial_metrics(id)
    )

Only one metric row is inserted ("proceeds_from_sales_of_property_and_equipment")
with three yearly values.
"""

def create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics(
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_values(
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            value     REAL    NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES financial_metrics(id)
        );
        """
    )


def populate_data(cur: sqlite3.Cursor):
    # Insert the single metric if it isn't already present
    metric_name = "proceeds_from_sales_of_property_and_equipment"
    cur.execute(
        "INSERT OR IGNORE INTO financial_metrics(name) VALUES (?)", (metric_name,)
    )
    cur.execute(
        "SELECT id FROM financial_metrics WHERE name = ?", (metric_name,)
    )
    metric_id = cur.fetchone()[0]

    yearly_values = {
        2015: 21.2,
        2016: 9.8,
        2017: 6.1,
    }

    for year, value in yearly_values.items():
        # Use INSERT OR IGNORE to avoid duplication if the script is rerun.
        cur.execute(
            """
            INSERT OR IGNORE INTO financial_values(metric_id, year, value)
            VALUES (?, ?, ?)
            """,
            (metric_id, year, value),
        )


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the SQLite DB to create")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
