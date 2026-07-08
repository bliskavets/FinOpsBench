import argparse
import sqlite3

"""
This script creates a very small SQLite database that contains exactly the
information needed to determine the impact of switching from FIFO to LIFO on
reported inventory balances for the year 2005 (and a bit of extra data for
context).

Table: inventory_balances
--------------------------------------------------------------
| year | fifo_net  | lifo_net  | note                        |
--------------------------------------------------------------
| 2005 | 1294310   | 1367099   | Closing balances 12-31-2005 |
| 2006 | 1380573   | 1463340   | Closing balances 12-30-2006 |
--------------------------------------------------------------

Columns
• year – fiscal year (INTEGER).
• fifo_net – inventory balance using FIFO in USD (INTEGER, in thousands).
• lifo_net – inventory balance using LIFO in USD (INTEGER, in thousands).
• note – free-text description, not needed for the calculation but helpful if
  an agent tries to inspect the row.

Only two rows are inserted for simplicity. The agent will need to fetch the
FIFO and LIFO balances for 2005 and compute the percentage difference
(≈ 5.6 %).
"""

def create_database(path: str):
    conn = sqlite3.connect(path)
    c = conn.cursor()

    # Drop table if it already exists so the script is idempotent
    c.execute("DROP TABLE IF EXISTS inventory_balances")

    # Create the table
    c.execute(
        """
        CREATE TABLE inventory_balances (
            year INTEGER PRIMARY KEY,
            fifo_net INTEGER NOT NULL,
            lifo_net INTEGER NOT NULL,
            note TEXT
        )
        """
    )

    # Insert the two rows that appear in the narrative
    data_rows = [
        (2005, 1294310, 1367099, "Closing balances 12-31-2005"),
        (2006, 1380573, 1463340, "Closing balances 12-30-2006"),
    ]
    c.executemany("INSERT INTO inventory_balances VALUES (?, ?, ?, ?)", data_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
