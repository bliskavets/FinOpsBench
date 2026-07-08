import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a minimal sqlite database holding site-acquisition statistics.

    The schema is intentionally simple – just enough to answer the question
    "What portion of the new sites acquired or constructed during 2010 is
    located outside United States?".
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean slate (if the file already exists from a previous run)
    cur.execute("DROP TABLE IF EXISTS site_acquisitions;")

    # year – integer (e.g., 2010)
    # region_type – text (either 'domestic' or 'international')
    # sites_built – integer number of new sites acquired or constructed
    cur.execute(
        """
        CREATE TABLE site_acquisitions (
            year INTEGER NOT NULL,
            region_type TEXT NOT NULL,
            sites_built INTEGER NOT NULL,
            PRIMARY KEY (year, region_type)
        );
        """
    )

    # Populate with the figures extracted from the 10-K snippet
    rows = [
        (2010, "domestic", 947),
        (2010, "international", 6865),
        # Additional historical data (not required for the answer but makes the DB look realistic)
        (2009, "domestic", 528),
        (2009, "international", 3022),
        (2008, "domestic", 160),
        (2008, "international", 801),
    ]
    cur.executemany(
        "INSERT INTO site_acquisitions (year, region_type, sites_built) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB relevant to the scenario.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
