import argparse, sqlite3, os

def create_db(db_path: str):
    """Creates a simple SQLite database with a single table that stores acquisition information
    needed to answer the question about the ECP & AIS business combination."""

    # Ensure the folder exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A very small schema that is just enough to answer the question
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            transaction_name TEXT NOT NULL,
            cash_consideration INTEGER NOT NULL,           -- in thousands of dollars
            contingent_consideration INTEGER NOT NULL,     -- in thousands of dollars
            total_consideration INTEGER NOT NULL           -- in thousands of dollars
        );
        """
    )

    # Insert the single relevant transaction (values are in thousands, as shown in the table)
    cur.execute(
        """
        INSERT INTO acquisitions (transaction_name, cash_consideration, contingent_consideration, total_consideration)
        VALUES (?, ?, ?, ?);
        """,
        (
            "ECP & AIS Combination",
            15750,   # cash consideration (in thousands)
            6000,    # contingent consideration (in thousands)
            21750    # total consideration (in thousands)
        )
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the ECP & AIS acquisition scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to save the SQLite database")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()