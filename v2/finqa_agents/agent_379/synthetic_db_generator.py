import argparse
import sqlite3

# Synthetic database generator for the Humana acquisition assets example.
# It only creates the structures needed to answer the question
# "what is the percentage of property and equipment and other assets among the total assets?"

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A simple table that stores every line of the tangible-asset section of the acquisition footnote
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_assets (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name      TEXT    NOT NULL,
            amount_thousands REAL   NOT NULL -- values are in thousands, negatives allowed for liabilities
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = [
        ("cash and cash equivalents",                          15270),
        ("investment securities",                              84527),
        ("premiums receivable and other current assets",       20616),
        ("property and equipment and other assets",             6847),
        ("medical and other expenses payable",                -71063),
        ("other current liabilities",                         -21604),
        ("other liabilities",                                    -82),
        # the net tangible assets figure is derived, so we store it as a convenience row
        ("net tangible assets acquired",                       34511),
    ]

    cur.executemany(
        "INSERT INTO acquisition_assets (asset_name, amount_thousands) VALUES (?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Humana acquisition assets example.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite db will be saved")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()