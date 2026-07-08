import argparse
import sqlite3
from pathlib import Path

# Synthetic database generator for the finance scenario
# Creates the smallest database that still allows answering the target question.
# The DB contains one table "debt_summary" holding the relevant aggregated values.

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS debt_summary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT UNIQUE NOT NULL,
    amount INTEGER NOT NULL -- stored in thousands of USD as in the original table
);
"""

# Rows that are strictly necessary for computing the answer.
# The key is the label, the value is the numeric amount taken from the original table.
DATA = {
    "total_maturities": 3347676,  # in thousands USD
    "senior_notes_payable_and_other_debt": 3360499  # in thousands USD
}

def generate_db(output_path: Path):
    """Create the SQLite database with the minimal schema and data needed."""
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create table
    cur.execute(CREATE_TABLE_SQL)

    # Insert data (upsert semantics in case the script is re-run)
    for label, amount in DATA.items():
        cur.execute(
            "INSERT INTO debt_summary (label, amount) VALUES (?, ?) "
            "ON CONFLICT(label) DO UPDATE SET amount = excluded.amount;",
            (label, amount)
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    # Ensure parent directory exists
    if output_path.parent != Path('.'):
        output_path.parent.mkdir(parents=True, exist_ok=True)

    generate_db(output_path)
    print(f"Synthetic database generated at {output_path.resolve()}")


if __name__ == "__main__":
    main()