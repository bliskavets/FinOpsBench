import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
----------------------------------
Creates a minimal SQLite database that contains the information
necessary to answer the question:

  "Containerboard sales volume to external domestic and export customers
   decreased by how many tons in the year ended December 31, 2003 from 2002?"

Schema
======
Table: containerboard_sales_volumes
----------------------------------
| year (INTEGER) | customer_segment (TEXT) | volume_tons (INTEGER) |

Only two rows are strictly needed, but they are stored with explicit
customer_segment so the same table could, in principle, hold more
segments or years if we extend the problem later on.
"""

def generate_db(db_path: Path) -> None:
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Create table -------------------------------------------------------
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS containerboard_sales_volumes (
            year INTEGER NOT NULL,
            customer_segment TEXT NOT NULL,
            volume_tons INTEGER NOT NULL,
            PRIMARY KEY (year, customer_segment)
        );
        """
    )

    # 2. Insert the two relevant rows --------------------------------------
    data = [
        (2002, "external_domestic_and_export_customers", 477_000),
        (2003, "external_domestic_and_export_customers", 445_000),
    ]
    cursor.executemany(
        """INSERT OR REPLACE INTO containerboard_sales_volumes
               (year, customer_segment, volume_tons)
               VALUES (?, ?, ?);""",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the containerboard scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()
