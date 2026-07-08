import argparse
import sqlite3

# ----------------------------------------------------------------------------
# Synthetic database generator (basic version)
# ----------------------------------------------------------------------------
# This generator creates the **minimal** schema and data necessary to answer
# the question:
#   "What was the change in millions between 2014 and 2015 of foreign currency
#    transaction gains (losses) for AES Corporation?"
#
# Schema
#   fx_transaction_gains
#       id               INTEGER  primary key
#       company          TEXT
#       year             INTEGER
#       amount_millions  INTEGER   -- signed integer value, e.g. -34 means
#                                    a 34-million loss
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_transaction_gains (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            company          TEXT NOT NULL,
            year             INTEGER NOT NULL,
            amount_millions  INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required for the task."""
    data_rows = [
        # AES Corporation rows (critical for the answer)
        ("aes corporation", 2014, -34),
        ("aes corporation", 2015, -31),
        # Additional context rows (not strictly required but useful for realism)
        ("aes corporation", 2016, -50),
        ("chile",            2014, -30),
        ("chile",            2015, -18),
        ("chile",            2016,  -9),
        ("argentina",        2014,  66),
        ("argentina",        2015, 124),
        ("argentina",        2016,  37),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO fx_transaction_gains (company, year, amount_millions)
             VALUES (?, ?, ?)""",
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite file to create.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
