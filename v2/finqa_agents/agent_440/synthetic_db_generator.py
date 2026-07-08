import argparse
import sqlite3

"""Synthetic database generator for the American Tower Corp. derivative disclosure snippet.

This generator creates a minimal SQLite database that contains exactly the
numeric elements required to compute the 2007 pre-tax aggregate net unrealized
loss:
    pre_tax_loss = after_tax_loss + tax_provision

The table is intentionally kept small at this stage.  Additional complexity will
be introduced in the augmented version.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unrealized_losses (
            year INTEGER PRIMARY KEY,
            after_tax_loss_million REAL,   -- reported net unrealized loss (after tax)
            tax_provision_million  REAL    -- related tax provision / benefit
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the figures extracted from the narrative for 2008 and 2007."""
    cur = conn.cursor()

    # The narrative states: aggregate net unrealized loss of $15.8M (2008) and $3.2M (2007)
    # with corresponding tax provisions of $10.2M (2008) and $2.0M (2007).
    data = [
        (2008, 15.8, 10.2),
        (2007, 3.2, 2.0),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO unrealized_losses (year, after_tax_loss_million, tax_provision_million) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()