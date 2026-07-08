import argparse
import sqlite3
import os

"""
This script generates a **very small** SQLite database that contains just enough
information for answering the question:
    "What percent of total accumulated other comprehensive income is from 2007?"

Schema (initial version):
--------------------------------------------------------------
oci_summary (
    component_name   TEXT PRIMARY KEY,
    balance_2006     REAL,   -- balance at December 31, 2006 (millions)
    oci_change       REAL,   -- other comprehensive income/(loss) during 2007 (millions)
    balance_2007     REAL    -- balance at December 31, 2007 (millions)
)

Only one row is strictly necessary – the *total* ("accumulated other comprehensive
income").  Additional component rows are deliberately omitted at this initial stage;
they will be added in the augmented generator.
"""

def create_db(db_path: str):
    # Remove existing file to start cleanly (useful during repeated testing)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE oci_summary (
            component_name TEXT PRIMARY KEY,
            balance_2006   REAL,
            oci_change     REAL,
            balance_2007   REAL
        )
        """
    )

    # Insert the single required row for the calculation
    cur.execute(
        """
        INSERT INTO oci_summary (component_name, balance_2006, oci_change, balance_2007)
        VALUES (?, ?, ?, ?)
        """,
        (
            "accumulated other comprehensive income",  # component_name
            209.2,  # balance at 12/31/2006  (in millions)
            81.1,   # other comprehensive income/(loss) during 2007 (in millions)
            290.3   # balance at 12/31/2007 (in millions)
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
