import argparse
import sqlite3


def create_schema(conn: sqlite3.Connection):
    """Create the table structure necessary for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with synthetic (but task-consistent) values."""
    data = [
        # 2016 figures
        (2016, "second_generation_leasing_costs", 27029),
        (2016, "other_deferred_leasing_costs", 38410),
        # Include extra categories that are irrelevant to the final answer – noise for the agent
        (2016, "second_generation_tenant_improvements", 24622),
        (2016, "building_improvements", 7698),
        # 2015 figures (relevant year)
        (2015, "second_generation_leasing_costs", 24471),
        (2015, "other_deferred_leasing_costs", 30790),
        (2015, "second_generation_tenant_improvements", 28681),
        (2015, "building_improvements", 8748),
        # 2014 figures
        (2014, "second_generation_leasing_costs", 37898),
        (2014, "other_deferred_leasing_costs", 31503),
        (2014, "second_generation_tenant_improvements", 51699),
        (2014, "building_improvements", 9224),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO capital_expenditures (year, category, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten",
    )
    args = parser.parse_args()

    # Create (or overwrite) the SQLite database
    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
