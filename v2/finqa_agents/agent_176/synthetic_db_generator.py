import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic Database Generator for Operating Expense Scenario
# ---------------------------------------------------------------------------
# This script builds an SQLite database that contains only the information
# required to compute the answer for the question:
#   "the 2011 to 2012 change in equipment and other rents is what percent of
#    the total expense increase in 2012?"
#
# The minimal schema is a single table `operating_expenses` with the columns:
#   - category  (TEXT)   : name of the cost line (e.g. "fuel")
#   - year      (INTEGER): fiscal year the amount relates to
#   - amount_mn (REAL)   : expense amount in millions
#
# Only the rows needed for the answer are inserted (total and equipment & other
# rents for 2011 and 2012).  Extra, irrelevant rows for other categories are
# also added to ensure the environment is not trivial.
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotent run)
    cur.execute("DROP TABLE IF EXISTS operating_expenses")

    # Create schema
    cur.execute(
        """
        CREATE TABLE operating_expenses (
            category TEXT NOT NULL,
            year     INTEGER NOT NULL,
            amount_mn REAL NOT NULL,
            PRIMARY KEY (category, year)
        )
        """
    )

    # Data taken from the scenario table (amounts already converted to numeric)
    data = [
        ("compensation and benefits", 2012, 4685),
        ("compensation and benefits", 2011, 4681),
        ("fuel", 2012, 3608),
        ("fuel", 2011, 3581),
        ("purchased services and materials", 2012, 2143),
        ("purchased services and materials", 2011, 2005),
        ("depreciation", 2012, 1760),
        ("depreciation", 2011, 1617),
        ("equipment and other rents", 2012, 1197),
        ("equipment and other rents", 2011, 1167),
        ("other", 2012, 788),
        ("other", 2011, 782),
        ("total", 2012, 14181),
        ("total", 2011, 13833),
        # Add a few noisy 2010 rows to increase complexity
        ("fuel", 2010, 2486),
        ("total", 2010, 11984),
        ("equipment and other rents", 2010, 1142),
    ]

    cur.executemany(
        "INSERT INTO operating_expenses (category, year, amount_mn) VALUES (?, ?, ?)",
        data,
    )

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

    build_database(args.output)


if __name__ == "__main__":
    main()