import argparse
import sqlite3

# Numeric values extracted from the scenario text. We purposely keep the
# database minimal – only the information required to compute the 2016
# effective tax-rate is included, plus a couple of distraction rows for
# earlier years.
DATA = {
    "share_based_compensation": [
        (2014, 29793),
        (2015, 21056),
        (2016, 30809),
    ],
    "income_tax_benefit": [
        (2014, 7126),
        (2015, 6907),
        (2016, 9879),
    ],
}

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_based_compensation (
            year INTEGER PRIMARY KEY,
            expense INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS income_tax_benefit (
            year INTEGER PRIMARY KEY,
            benefit INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO share_based_compensation(year, expense) VALUES (?, ?)",
        DATA["share_based_compensation"],
    )
    cur.executemany(
        "INSERT INTO income_tax_benefit(year, benefit) VALUES (?, ?)",
        DATA["income_tax_benefit"],
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
