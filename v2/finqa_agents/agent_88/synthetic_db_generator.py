import argparse
import sqlite3


def create_synthetic_db(db_path: str):
    """Create a minimal SQLite database that models the tax-controversy years
    mentioned in the scenario.  The question we ultimately need to answer is
    "How many distinct tax years are currently involved in tax controversies?"

    We model every disclosed range of years as one record in the table
    `controversy_ranges`.  Each record has an `id`, `start_year`, and
    `end_year` (inclusive).

    Ranges used here come directly from the scenario text (with the corrupted
    PDF en-dash substituted by the hard-coded 2013 artefact already cleaned
    up):
        1. 1999–2005
        2. 2006–2008
        3. 2007–2009
    """

    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()

    # Start with a clean slate ------------------------------------------------
    cursor.execute("DROP TABLE IF EXISTS controversy_ranges")

    # Create table -----------------------------------------------------------
    cursor.execute(
        """
        CREATE TABLE controversy_ranges (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            start_year INTEGER NOT NULL,
            end_year   INTEGER NOT NULL
        )
        """
    )

    # Insert the three ranges extracted from the scenario --------------------
    controversy_data = [
        (1999, 2005),
        (2006, 2008),
        (2007, 2009),
    ]
    cursor.executemany(
        "INSERT INTO controversy_ranges (start_year, end_year) VALUES (?, ?)",
        controversy_data,
    )

    connection.commit()
    connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_synthetic_db(args.output)
