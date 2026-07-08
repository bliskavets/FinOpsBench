import argparse
import sqlite3


def create_database(db_path: str):
    """Create a minimalist SQLite database holding share-repurchase data.

    The schema is PURPOSE-BUILT for the question: we only store, for each year,
    (i) the total cash spent on buybacks (in *billions* of USD) and
    (ii) the total number of shares repurchased (in *millions* of shares).
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh start – drop if exists (helps during dev / repeated runs)
    cur.execute("DROP TABLE IF EXISTS share_repurchases;")

    cur.execute(
        """
        CREATE TABLE share_repurchases (
            year INTEGER PRIMARY KEY,
            cash_spent_billion REAL NOT NULL,
            shares_bought_million REAL NOT NULL
        );
        """
    )

    # Populate with the three years mentioned in the narrative.
    sample_rows = [
        # year, cash (USD billions), shares (millions)
        (2014, 1.9, 11.5),
        (2015, 3.1, 15.2),
        (2016, 2.1, 8.9),
    ]
    cur.executemany(
        "INSERT INTO share_repurchases (year, cash_spent_billion, shares_bought_million) VALUES (?,?,?);",
        sample_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
