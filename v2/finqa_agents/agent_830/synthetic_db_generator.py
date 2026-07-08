import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic Database Generator for PMI vs S&P500 Cumulative Return Scenario
# ---------------------------------------------------------------------------
# The script creates an SQLite database that contains the minimal information
# required to answer the question:
#     "What was the difference in percentage cumulative total shareholder
#      return on PMI's common stock versus the S&P 500 index for the five
#      years ended December 31, 2015?"
# ---------------------------------------------------------------------------
# The database consists of a single table `shareholder_returns` with the
# following columns:
#   date              TEXT   (e.g., "december 31 2015")
#   pmi_value         REAL   (cumulative $ value of a $100 investment in PMI)
#   comp_group_value  REAL   (cumulative $ value for the compensation survey
#                             group – kept for completeness, not needed for
#                             the final answer)
#   sp500_value       REAL   (cumulative $ value of a $100 investment in the
#                             S&P 500 index)
# ---------------------------------------------------------------------------

TABLE_DEFINITION = """
CREATE TABLE IF NOT EXISTS shareholder_returns (
    date TEXT PRIMARY KEY,
    pmi_value REAL NOT NULL,
    comp_group_value REAL NOT NULL,
    sp500_value REAL NOT NULL
);
"""

# Data extracted from the scenario narrative
DATA_ROWS = [
    ("december 31 2010", 100.00, 100.00, 100.00),
    ("december 31 2011", 139.80, 114.10, 102.10),
    ("december 31 2012", 154.60, 128.00, 118.50),
    ("december 31 2013", 167.70, 163.60, 156.80),
    ("december 31 2014", 164.20, 170.10, 178.30),
    ("december 31 2015", 186.20, 179.20, 180.80)
]

def create_database(db_path: str):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        # Ensure a clean slate if the script is rerun
        cur.execute("DROP TABLE IF EXISTS shareholder_returns;")
        cur.execute(TABLE_DEFINITION)

        cur.executemany(
            "INSERT INTO shareholder_returns (date, pmi_value, comp_group_value, sp500_value) VALUES (?, ?, ?, ?);",
            DATA_ROWS,
        )
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for PMI vs S&P500 scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database to create")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database successfully generated at {args.output}")


if __name__ == "__main__":
    main()
