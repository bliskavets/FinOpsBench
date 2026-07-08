import argparse
import sqlite3
import os

# Hard-coded purchase price allocation data for the UCS acquisition
data_rows = [
    (1, "UCS Acquisition", "total current assets", 10657),
    (1, "UCS Acquisition", "goodwill", 35431),
    (1, "UCS Acquisition", "customer-related intangible assets", 16500),
    (1, "UCS Acquisition", "trademark", 3100),
    (1, "UCS Acquisition", "property and equipment", 19132),
    (1, "UCS Acquisition", "other long-term assets", 13101),
    (1, "UCS Acquisition", "total assets acquired", 97921),
    (1, "UCS Acquisition", "current liabilities", -7245),
    (1, "UCS Acquisition", "notes payable", -8227),
    (1, "UCS Acquisition", "deferred income taxes and other long-term liabilities", -7449),
    (1, "UCS Acquisition", "total liabilities assumed", -22921),
    (1, "UCS Acquisition", "net assets acquired", 75000),
]


def create_db(path: str):
    # Remove existing db if present so regeneration is deterministic
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # One simple table is enough for the basic environment
    cur.execute(
        """
        CREATE TABLE purchase_price_allocation (
            acquisition_id INTEGER,
            acquisition_name TEXT,
            category TEXT,
            amount INTEGER,
            PRIMARY KEY (acquisition_id, category)
        )
        """
    )

    cur.executemany(
        "INSERT INTO purchase_price_allocation VALUES (?, ?, ?, ?)", data_rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
