import argparse, sqlite3, os
from datetime import date

def create_database(db_path: str):
    # remove the db if it exists to guarantee idempotency for repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table that records how many "doors" (sales outlets) we have per geographic
    # region for a particular fiscal closing date.  The "doors" metric is what the
    # question ultimately revolves around.
    cur.execute(
        """
        CREATE TABLE wholesale_doors (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            region      TEXT NOT NULL,
            doors       INTEGER NOT NULL,
            as_of_date  TEXT NOT NULL
        );
        """
    )

    # The factual data extracted from the scenario (March 29, 2014)
    data_rows = [
        ("The Americas", 6459, "2014-03-29"),
        ("Europe",        4864, "2014-03-29"),
        ("Asia",           130, "2014-03-29"),
        # we store the explicit total as well since the narrative gives it
        ("Total",        11453, "2014-03-29"),
    ]

    cur.executemany(
        "INSERT INTO wholesale_doors (region, doors, as_of_date) VALUES (?,?,?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
