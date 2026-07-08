import sqlite3, argparse, os, random, datetime

def create_database(path: str):
    # Remove old db if exists to avoid appending duplicates during repeated runs
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Table to hold operating revenue information by segment and year
    cur.execute(
        """
        CREATE TABLE revenue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            segment TEXT NOT NULL,
            amount_millions INTEGER NOT NULL
        )
        """
    )

    # Table to hold special one-off gains that may inflate revenue figures
    cur.execute(
        """
        CREATE TABLE special_gains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            description TEXT NOT NULL,
            amount_millions INTEGER NOT NULL
        )
        """
    )

    # -------------------------------------------------
    # INSERT ONLY THE DATA NEEDED TO ANSWER THE QUESTION
    # -------------------------------------------------

    # Total Treasury & Securities Services revenue for 2003
    cur.execute(
        """INSERT INTO revenue (year, segment, amount_millions)
               VALUES (2003, 'Total Treasury & Securities Services', 3992)"""
    )

    # The special gain embedded in 2003 figures (footnote “a” – $41m)
    cur.execute(
        """INSERT INTO special_gains (year, description, amount_millions)
               VALUES (2003, 'Gain on sale of nonstrategic business', 41)"""
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()