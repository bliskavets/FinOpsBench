import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (initial version)
# -----------------------------------------------------------------------------
# This script creates the minimal SQLite schema that contains exactly the
# information required to answer the question:
#   "Is the long-term debt maturing in 2021 greater than 2022?"
#
# The only required information is the scheduled long-term debt maturities for
# 2021 and 2022. For completeness we also store the neighbouring years that
# were present in the original disclosure (2018-2020).  
# -----------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table for long-term debt maturities
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS long_term_debt_maturities (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL  -- Amount in USD millions
        );
        """
    )

    # 2. Populate table with the values extracted from the scenario
    data = [
        (2018, 550.0),
        (2019, 397.0),
        (2020, 300.0),
        (2021, 1017.0),
        (2022, 497.0),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO long_term_debt_maturities(year, amount_millions) VALUES(?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic finance DB generator (initial version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
