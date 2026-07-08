import argparse
import os
import sqlite3

# Data that will populate the synthetic DB (taken from the disclosure table)
DATA = {
    "bank":        {"2011": 35066, "2012": 38280, "2013": 8013, "2014": 7620, "2015": 6380, "thereafter": 17875},
    "non-bank":    {"2011": 15213, "2012": 25950, "2013": 7858, "2014": 5187, "2015": 3416, "thereafter": 18381},
    "parent company": {"2011": 21194, "2012": 30004, "2013": 21348, "2014": 19096, "2015": 12131, "thereafter": 88171},
    "total":       {"2011": 71473, "2012": 94234, "2013": 37219, "2014": 31903, "2015": 21927, "thereafter": 124427}
}


def create_db(db_path: str):
    """Create the sqlite database and populate it with the subsidiary obligation data."""
    # Remove existing DB if present so that the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table for obligations
    cur.execute(
        """
        CREATE TABLE obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            period TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert rows
    for entity, period_dict in DATA.items():
        for period, amount in period_dict.items():
            cur.execute(
                "INSERT INTO obligations (entity, period, amount) VALUES (?, ?, ?)",
                (entity, period, amount)
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic sqlite DB containing subsidiary trust obligation data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()