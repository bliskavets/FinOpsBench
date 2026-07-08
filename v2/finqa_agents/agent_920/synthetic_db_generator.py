import argparse
import sqlite3


def create_db(db_path: str):
    """Build the minimal SQLite schema needed for the task and populate it.

    The schema models asset-retirement-obligation (ARO) balances at two
    reference points in every fiscal year – the beginning (start_of_year)
    and the end (end_of_year).  Only the rows required to compute the
    2007→2008 change are strictly necessary, but we add a handful of extra
    records for neighbouring years to make the environment slightly less
    trivial.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_retirement_obligations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            reference_point TEXT    NOT NULL,          -- 'start_of_year' / 'end_of_year'
            amount_million  REAL    NOT NULL           -- dollar amount in millions
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data
    # ------------------------------------------------------------------
    seed_rows = [
        # 2008 figures – these are the two values actually needed
        (2008, "start_of_year", 1134.0),   # equals 2007 year-end balance
        (2008, "end_of_year",   965.0),

        # Additional neighbouring-year records to add some noise
        (2007, "start_of_year", 1040.0),
        (2007, "end_of_year",   1134.0),
        (2009, "start_of_year",  965.0),
        (2009, "end_of_year",   1102.0),
    ]

    cur.executemany(
        """INSERT INTO asset_retirement_obligations
               (fiscal_year, reference_point, amount_million)
               VALUES (?, ?, ?);""",
        seed_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the ARO task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()