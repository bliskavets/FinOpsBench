import argparse
import sqlite3
from pathlib import Path

"""
This script generates a minimal SQLite database that contains all data
needed to calculate the total deemed proceeds from the RSUs granted in
connection with the IPO.  Only the fields relevant for answering the
question are stored in the database so that higher-level tool
abstractions can query it later.

The schema is intentionally simple at this stage (will be expanded in
the augmented version).

Table: equity_awards
-------------------------------------------------------------
| id (PK) | award_type | units_granted | fair_value_per_unit |
-------------------------------------------------------------
• award_type            : Text label such as "RSU", "Option", etc.
• units_granted         : Integer number of awards granted.
• fair_value_per_unit   : Numeric amount (grant-date fair value).
"""

def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh start – drop the table if it already exists
    cur.execute("DROP TABLE IF EXISTS equity_awards")

    # Create schema
    cur.execute(
        """
        CREATE TABLE equity_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            award_type TEXT NOT NULL,
            units_granted INTEGER NOT NULL,
            fair_value_per_unit REAL NOT NULL
        )
        """
    )

    # Insert the single RSU grant that matters for the question
    cur.execute(
        """
        INSERT INTO equity_awards (award_type, units_granted, fair_value_per_unit)
        VALUES (?, ?, ?)
        """,
        ("RSU", 1416543, 17.03),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()
    db_path = Path(args.output)

    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()