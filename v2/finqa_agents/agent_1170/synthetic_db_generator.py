import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a minimal SQLite database that contains the data needed to answer
    the question about commercial mortgage securitizations for 2013, 2012 and 2011.

    The schema is intentionally simple at this stage – it will be enriched in the
    augmented version of the environment.  One table (securitized_assets) holds
    each asset class, the fiscal year and the amount securitized (in millions).
    """
    # Ensure target directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so that repeated runs start fresh
    cur.execute("DROP TABLE IF EXISTS securitized_assets")

    cur.execute(
        """
        CREATE TABLE securitized_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_type TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_mn INTEGER NOT NULL
        )
        """
    )

    # Populate with the figures extracted from the narrative/table in the prompt
    # Amounts are already stated in millions (as integers).
    initial_rows = [
        ("commercial mortgages", 2013, 6086),
        ("commercial mortgages", 2012, 300),
        ("commercial mortgages", 2011, 2014),
        # A handful of additional rows so the DB looks more realistic and can
        # later be used to craft multi-hop reasoning chains.
        ("residential mortgages", 2013, 29772),
        ("residential mortgages", 2012, 33755),
        ("residential mortgages", 2011, 40131),
        ("other financial assets", 2013, 2014),
        ("other financial assets", 2012, 2014),
        ("other financial assets", 2011, 269),
    ]

    cur.executemany(
        "INSERT INTO securitized_assets (asset_type, fiscal_year, amount_mn) VALUES (?, ?, ?)",
        initial_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()