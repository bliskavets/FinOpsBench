import argparse
import sqlite3

# Data reflecting the table found in the scenario description
RAW_DATA = [
    # year, category, miles
    (2013, "route", 31838),
    (2013, "other main line", 6766),
    (2013, "passing lines and turnouts", 3167),
    (2013, "switching and classification yard lines", 9090),
    (2013, "total miles", 50861),

    (2012, "route", 31868),
    (2012, "other main line", 6715),
    (2012, "passing lines and turnouts", 3124),
    (2012, "switching and classification yard lines", 9046),
    (2012, "total miles", 50753),
]

def create_db(path: str):
    """Create the sqlite database and populate it with the minimal data needed
    for answering the question.
    """
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create a single table that stores track-mile values by category and year.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS track_miles (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            miles INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        )
        """
    )

    # Populate the table.
    cur.executemany(
        "INSERT OR REPLACE INTO track_miles (year, category, miles) VALUES (?, ?, ?)",
        RAW_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
