import argparse
import sqlite3
import os


def generate_db(db_path: str):
    """Generate a minimal SQLite database containing the data that is necessary
    to compute the mathematical range for foreign currency translation
    adjustments for 2013 and 2014.
    """
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Connect (this will create the file)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table that will hold the figures
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL -- stored in thousands, same as the source disclosure
        );
        """
    )

    # Clean out any pre-existing data just in case the script is run twice
    cur.execute("DELETE FROM intangible_assets;")

    # Insert the two relevant rows from the disclosure (values in thousands)
    data = [
        (2013, "foreign currency translation adjustment", 9246),
        (2014, "foreign currency translation adjustment", -26074),
    ]

    cur.executemany(
        "INSERT INTO intangible_assets (year, item, amount_thousands) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Royal Caribbean scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    generate_db(args.output)
