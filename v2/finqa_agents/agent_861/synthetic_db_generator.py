import argparse
import sqlite3

"""
Synthetic Database Generator (initial version)
---------------------------------------------
Creates the minimal schema required to answer the question:
"Percent change of average shares outstanding when taking dilution into consideration in 2008?"

Schema:
    share_stats
        year                INTEGER PRIMARY KEY
        basic               REAL    -- weighted average shares outstanding for basic EPS
        dilutive_effect     REAL    -- effect of dilutive stock options and other equity awards
        diluted             REAL    -- weighted average shares outstanding for diluted EPS

Only the rows for 2006-2008 that are needed for this particular task are inserted.
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists to allow repeatable runs
    cur.execute("DROP TABLE IF EXISTS share_stats")

    cur.execute(
        """
        CREATE TABLE share_stats (
            year            INTEGER PRIMARY KEY,
            basic           REAL,
            dilutive_effect REAL,
            diluted         REAL
        )
        """
    )

    # Insert the data extracted from the scenario's markdown table
    data = [
        (2006, 243.0, 2.4, 245.4),
        (2007, 235.5, 2.0, 237.5),
        (2008, 227.3, 1.0, 228.3),
    ]
    cur.executemany("INSERT INTO share_stats VALUES (?,?,?,?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for financial scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()