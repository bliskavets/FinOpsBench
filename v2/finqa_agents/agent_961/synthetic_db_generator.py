import argparse
import sqlite3
import os

# Hard-coded synthetic figures extracted from the scenario
DATA = [
    (2011, 20963),  # (year, net cash provided by operating activities)
    (2012, 18884),
    (2013, 20776),
]

def build_db(path: str):
    # Remove existing DB if any to ensure idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Simple schema that is sufficient for the initial (non-augmented) setup
    cur.execute(
        """
        CREATE TABLE cash_flow (
            year INTEGER PRIMARY KEY,
            net_cash_operating INTEGER -- stored in millions of dollars
        );
        """
    )

    cur.executemany(
        "INSERT INTO cash_flow (year, net_cash_operating) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be created")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()