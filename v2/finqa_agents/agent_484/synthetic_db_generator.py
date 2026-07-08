import sqlite3
import argparse
import os


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the first-stage environment."""
    cur = conn.cursor()

    # Table that stores each purchase / acquisition deal
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchases (
            purchase_id     INTEGER PRIMARY KEY,
            location        TEXT NOT NULL,
            description     TEXT,
            total_price_mn  REAL NOT NULL       -- total purchase price in millions
        );
        """
    )

    # Table that stores how much of the price was allocated to various categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allocations (
            purchase_id     INTEGER,
            category        TEXT NOT NULL,
            amount_mn       REAL NOT NULL,      -- allocation amount in millions
            FOREIGN KEY(purchase_id) REFERENCES purchases(purchase_id)
        );
        """
    )

    conn.commit()


def populate_sample_data(conn: sqlite3.Connection):
    """Insert the deal that is relevant for the question."""
    cur = conn.cursor()

    # Deal: 161 acres undeveloped land + 12-acre container storage facility in Houston
    houston_deal_id = 1
    cur.execute(
        """
        INSERT INTO purchases(purchase_id, location, description, total_price_mn)
        VALUES (?, ?, ?, ?);
        """,
        (
            houston_deal_id,
            "Houston",
            "161 acres of undeveloped land and 12-acre container storage facility",
            89.7,
        ),
    )

    # Allocation breakdown for this deal (all numbers in millions)
    allocations = [
        (houston_deal_id, "in-service real estate assets", 64.1),
        (
            houston_deal_id,
            "undeveloped land and container storage facility",
            20.0,
        ),
        (houston_deal_id, "lease related intangible assets", 5.4),
        (
            houston_deal_id,
            "working capital related assets and liabilities",
            0.2,  # balancing remainder
        ),
    ]
    cur.executemany(
        "INSERT INTO allocations(purchase_id, category, amount_mn) VALUES (?,?,?);",
        allocations,
    )

    conn.commit()


def main(output_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Remove existing database to have a clean slate
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_sample_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB containing purchase allocation data for the financial scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be written.",
    )
    args = parser.parse_args()

    main(args.output)
