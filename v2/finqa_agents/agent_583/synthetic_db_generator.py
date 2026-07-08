import argparse
import os
import sqlite3
from datetime import datetime

"""
This script builds a minimal synthetic sqlite database that contains
all information required to answer the question:
"disco losses improved by how much in 2001?"

Schema created
--------------
1. discontinued_operations_metrics
   • year                INTEGER  (e.g., 1999)
   • revenue_million     REAL     (supplementary, not needed for the answer)
   • pretax_loss_million REAL     (the figure we will need)

The pretax loss figures are populated according to the scenario text:
   1999 – 4  (million)
   2000 – 31 (million)
   2001 – 58 (million)

The script can be run as a module or from the command-line:
python synthetic_db_generator.py --output synthetic_finance.db
"""

def build_database(db_path: str):
    # Remove existing file so that repeated runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE discontinued_operations_metrics (
            year INTEGER PRIMARY KEY,
            revenue_million REAL,
            pretax_loss_million REAL
        );
        """
    )

    # Insert synthetic rows
    rows = [
        (1999, 7.0, 4.0),   # revenue from scenario (7 million), loss 4
        (2000, 74.0, 31.0), # revenue 74 million, loss 31
        (2001, 287.0, 58.0) # revenue 287 million, loss 58
    ]
    cur.executemany(
        "INSERT INTO discontinued_operations_metrics (year, revenue_million, pretax_loss_million) VALUES (?,?,?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written.",
    )
    args = parser.parse_args()

    build_database(args.output)

    # Provide a small success message so that running the script directly is user-friendly
    print(f"Synthetic finance database successfully written to {args.output} (time: {datetime.utcnow().isoformat()} UTC)")


if __name__ == "__main__":
    main()