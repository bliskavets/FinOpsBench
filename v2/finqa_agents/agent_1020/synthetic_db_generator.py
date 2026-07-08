import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a synthetic SQLite database that contains only the information
    required to answer the question about American Tower’s 2012 prepaid and
    other current assets composition.

    The database contains a single table:
        prepaid_current_assets(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL -- stored in thousands USD
        )
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh start
    cur.execute("DROP TABLE IF EXISTS prepaid_current_assets")

    cur.execute(
        """
        CREATE TABLE prepaid_current_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # Data for 2012 (amounts are already in thousands, per disclosure)
    data_2012 = [
        (2012, "prepaid_income_tax", 57665),
        (2012, "prepaid_operating_ground_leases", 56916),
        (2012, "value_added_tax_and_other_consumption_tax_receivables", 22443),
        (2012, "prepaid_assets", 19037),
        (2012, "other_miscellaneous_current_assets", 66790),
        (2012, "balance_as_of_dec_31", 222851),
    ]

    # Data for 2011 (also in thousands) – included to make the DB look realistic
    data_2011 = [
        (2011, "prepaid_income_tax", 31384),
        (2011, "prepaid_operating_ground_leases", 49585),
        (2011, "value_added_tax_and_other_consumption_tax_receivables", 81276),
        (2011, "prepaid_assets", 28031),
        (2011, "other_miscellaneous_current_assets", 59997),
        (2011, "balance_as_of_dec_31", 250273),
    ]

    cur.executemany(
        "INSERT INTO prepaid_current_assets (fiscal_year, line_item, amount_thousands) VALUES (?, ?, ?)",
        data_2012 + data_2011,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the synthetic SQLite database for the financial scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    create_db(db_file)
