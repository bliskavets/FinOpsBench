import argparse
import sqlite3
from pathlib import Path

# Data reflecting the figures mentioned in the scenario description
# (values in millions of dollars)
CAT_LOSSES = [
    (2013, 194.0),
    (2014, 56.3),
    (2015, 53.8),
    (2016, 301.2),
    (2017, 1472.6),
]

def create_db(db_path: Path):
    """Create SQLite database and populate it with catastrophe loss data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create table every time for idempotency
    cur.execute("DROP TABLE IF EXISTS catastrophe_losses")
    cur.execute(
        """
        CREATE TABLE catastrophe_losses (
            year INTEGER NOT NULL,
            pre_tax_loss_million REAL NOT NULL,
            PRIMARY KEY (year)
        )
        """
    )

    cur.executemany(
        "INSERT INTO catastrophe_losses (year, pre_tax_loss_million) VALUES (?, ?)",
        CAT_LOSSES,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for catastrophe losses scenario.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic database created at {args.output.resolve()}")


if __name__ == "__main__":
    main()