import argparse
import sqlite3
from pathlib import Path

# Values extracted from the scenario description (in millions)
LOSS_DATA = [
    (2010, 571.1),
    (2011, 1300.4),
    (2012, 410.0),
    (2013, 195.0),
    (2014, 62.2)
]

def generate_db(db_path: Path):
    """Create a SQLite DB file containing catastrophe loss information."""
    if db_path.exists():
        db_path.unlink()  # Always start with a fresh database for reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the main table
    cur.execute(
        """
        CREATE TABLE catastrophe_losses (
            year INTEGER PRIMARY KEY,
            pre_tax_loss_millions REAL NOT NULL
        );
        """
    )

    # Insert data rows
    cur.executemany(
        "INSERT INTO catastrophe_losses (year, pre_tax_loss_millions) VALUES (?, ?);",
        LOSS_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for catastrophe losses scenario")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the output SQLite database file",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()
