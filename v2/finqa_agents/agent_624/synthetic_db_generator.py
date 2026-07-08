import argparse
import sqlite3

# Synthetic database generator for derivative instrument notional amounts
# The database will contain a single table "derivative_notional" with the following schema:
#   year INTEGER
#   contract_type TEXT  -- e.g. "foreign currency exchange contracts", "interest rate contracts", etc.
#   notional_millions REAL  -- amount in millions
#
# The data included are only those necessary to answer the target question.

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-generation
    cur.execute("DROP TABLE IF EXISTS derivative_notional")

    cur.execute(
        """
        CREATE TABLE derivative_notional (
            year INTEGER,
            contract_type TEXT,
            notional_millions REAL,
            PRIMARY KEY (year, contract_type)
        )
        """
    )

    # Populate rows for 2012 and 2011 as provided in the scenario
    rows = [
        # year, contract_type, notional (in millions)
        (2012, "foreign currency exchange contracts", 570.0),
        (2012, "interest rate contracts", 2150.0),
        (2012, "commodity contracts", 136.0),
        (2012, "total", 2856.0),
        (2011, "foreign currency exchange contracts", 1265.0),
        (2011, "interest rate contracts", 600.0),
        (2011, "commodity contracts", 175.0),
        (2011, "total", 2040.0),
    ]

    cur.executemany(
        "INSERT INTO derivative_notional (year, contract_type, notional_millions) VALUES (?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
