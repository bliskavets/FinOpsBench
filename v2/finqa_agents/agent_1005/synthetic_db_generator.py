import argparse
import sqlite3
import os


def create_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS lease_payments")

    # Create a simple table that captures the disclosure schedule
    cur.execute(
        """
        CREATE TABLE lease_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lessee TEXT NOT NULL,
            unit TEXT NOT NULL,
            payment_year TEXT NOT NULL,   -- e.g. '2004', '2005', 'years_thereafter', 'total'
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # Data from the Waterford 3 sale-leaseback disclosure (amounts in thousands)
    waterford_3_payments = {
        "2004": 31739,
        "2005": 14554,
        "2006": 18262,
        "2007": 18754,
        "2008": 22606,
        "years_thereafter": 366514,
        "total": 472429,
    }

    # Insert rows
    for payment_year, amount in waterford_3_payments.items():
        cur.execute(
            "INSERT INTO lease_payments (lessee, unit, payment_year, amount_thousands) VALUES (?, ?, ?, ?)",
            (
                "Entergy Louisiana",
                "Waterford 3",
                payment_year,
                amount,
            ),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()