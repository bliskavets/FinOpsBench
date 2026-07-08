import argparse
import sqlite3
import os


def create_synthetic_finance_db(path: str):
    """Create a minimal SQLite database containing the information
    necessary to answer the question about the share of properties
    that are classified as "outpatient medical" within Welltower’s
    2016 consolidated portfolio.
    """

    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Connect (will create the DB file if it does not exist)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: property_summary
    # ------------------------------------------------------------------
    # Each row represents an aggregated property type and the number of
    # properties in that category for the fiscal year 2016.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_summary (
            property_type TEXT PRIMARY KEY,
            properties_count INTEGER NOT NULL
        )
        """
    )

    # Remove any pre-existing rows (idempotency when regenerating)
    cur.execute("DELETE FROM property_summary")

    # Insert the three relevant property categories.
    data = [
        ("triple-net", 631),
        ("seniors housing operating", 420),
        ("outpatient medical", 262),
        # We purposely omit the totals row so that downstream logic must
        # calculate the grand total by summing the categories.
    ]
    cur.executemany(
        "INSERT INTO property_summary (property_type, properties_count) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite DB will be written",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)
