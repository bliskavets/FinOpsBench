import argparse
import sqlite3

# Hard-coded synthetic data needed for the basic environment.
# Only the data that is strictly necessary to solve the current
# question are inserted, but the schema is generic enough to be
# extended later in the augmented version.

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop tables if they exist (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS prices")
    cur.execute("DROP TABLE IF EXISTS commodities")

    # Main dimension table: commodities
    cur.execute(
        """
        CREATE TABLE commodities (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            unit        TEXT
        );
        """
    )

    # Fact table: yearly average prices for each commodity
    cur.execute(
        """
        CREATE TABLE prices (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id  INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            average_price REAL NOT NULL,
            FOREIGN KEY (commodity_id) REFERENCES commodities(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert commodity dimension rows
    commodities = [
        ("Brent Oil", "$/bbl"),
        ("WTI Oil", "$/bbl"),
        ("Natural Gas", "$/mmbtu"),
    ]
    cur.executemany("INSERT INTO commodities(name, unit) VALUES (?, ?)", commodities)

    # Helper to fetch commodity_id by name
    def cid(name: str) -> int:
        cur.execute("SELECT id FROM commodities WHERE name = ?", (name,))
        return cur.fetchone()[0]

    # Insert average yearly prices (only those needed for the task)
    price_rows = [
        # year, commodity, price
        (2018, "Brent Oil", 71.34),
        (2017, "Brent Oil", 54.12),
        (2016, "Brent Oil", 43.64),

        (2018, "WTI Oil", 65.23),
        (2017, "WTI Oil", 50.80),
        (2016, "WTI Oil", 43.29),

        (2018, "Natural Gas", 3.15),
        (2017, "Natural Gas", 2.99),
        (2016, "Natural Gas", 2.52),
    ]

    for year, comm_name, price in price_rows:
        cur.execute(
            "INSERT INTO prices(commodity_id, year, average_price) VALUES (?, ?, ?)",
            (cid(comm_name), year, price),
        )

    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created")
    args = parser.parse_args()

    main(args.output)
