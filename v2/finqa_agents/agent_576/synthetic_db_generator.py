import argparse
import sqlite3

# Data extracted from the disclosure table in the scenario
DATA = [
    ("2010", 283987, 7260, 25978, 250749),
    ("2011", 146147, 4455, 17710, 123982),
    ("2012", 108377, 3221, 15358, 89798),
    ("2013", 59947, 36838, 10281, 12828),
    ("2014", 13998, 2014, 8371, 5627),
    ("thereafter", 25579, 2014, 22859, 2720),
    ("total", 638035, 51774, 100557, 485704),
]


def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # One table is enough for the initial version
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS minimum_payments (
            period TEXT PRIMARY KEY,
            total INTEGER,
            capital_leases INTEGER,
            operating_leases INTEGER,
            sponsorship_lic_other INTEGER
        )
        """
    )

    cur.executemany(
        "INSERT OR REPLACE INTO minimum_payments VALUES (?,?,?,?,?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
