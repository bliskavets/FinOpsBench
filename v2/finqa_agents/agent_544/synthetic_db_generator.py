import argparse
import sqlite3


SCHEMA = """
CREATE TABLE IF NOT EXISTS securities_financing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    metric TEXT NOT NULL,
    amount REAL NOT NULL
);
"""

# Data extracted from the scenario’s markdown table (amounts in millions)
DATA = [
    # year, metric, amount
    (2010, "securities purchased under resale agreements", 222302),
    (2010, "securities borrowed", 123587),
    (2010, "securities sold under repurchase agreements", 262722),
    (2010, "securities loaned", 10592),
    (2009, "securities purchased under resale agreements", 195328),
    (2009, "securities borrowed", 119630),
    (2009, "securities sold under repurchase agreements", 245692),
    (2009, "securities loaned", 7835),
]


def generate_db(output_path: str):
    """Generate the synthetic SQLite database at *output_path*."""
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Build schema
    cur.executescript(SCHEMA)

    # Insert data
    cur.executemany(
        "INSERT INTO securities_financing (year, metric, amount) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Synthetic database created at {args.output}")