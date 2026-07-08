import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
This script creates a local SQLite database named ``synthetic_db.sqlite`` that stores the
payment figures extracted from the scenario description.  Only the data that is
required to answer the current question is inserted –– specifically, the yearly
amounts for the category **"deferred acquisition payments"**.

Table created
-------------
acquisition_payments
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    category    TEXT
    year_label  TEXT   -- keeps the textual label so we can store "thereafter" as well
    amount      REAL

Running the script multiple times is safe: the existing table is dropped and
re-created so that the contents are always the same.
"""

DB_FILE = "synthetic_finance.db"

# Data to populate the DB  (category, year_label, amount)
DATA = [
    ("deferred acquisition payments", "2010", 20.5),
    ("deferred acquisition payments", "2011", 34.8),
    ("deferred acquisition payments", "2012", 1.2),
    ("deferred acquisition payments", "2013", 1.1),
    ("deferred acquisition payments", "2014", 2.1),
    ("deferred acquisition payments", "thereafter", 0.3),
]


def create_database(db_file: str = DB_FILE):
    # Remove existing DB to keep the generation idempotent and clean.
    if os.path.exists(db_file):
        os.remove(db_file)

    conn = sqlite3.connect(db_file)
    cur = conn.cursor()

    # Re-create the table.
    cur.execute("DROP TABLE IF EXISTS acquisition_payments")
    cur.execute(
        """
        CREATE TABLE acquisition_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year_label TEXT NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # Insert the data rows.
    cur.executemany(
        "INSERT INTO acquisition_payments (category, year_label, amount) VALUES (?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_database()
    print(f"Synthetic database created at '{DB_FILE}'.")