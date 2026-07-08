import argparse
import sqlite3

# Synthetic database generator for the Avondale restructuring cost table.
# This DB will later be queried though abstracted helper tools – agents will
# never have direct SQL access.

def create_db(conn):
    cur = conn.cursor()

    # Drop the table if it exists so that repeated runs create a fresh DB.
    cur.execute("DROP TABLE IF EXISTS avondale_restructuring;")

    # A very small schema that mirrors the important parts of the disclosure
    # (only what is truly necessary for the question we want to answer).
    cur.execute(
        """
        CREATE TABLE avondale_restructuring (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period TEXT NOT NULL,                -- e.g. 'balance at december 31 2010'
            category TEXT NOT NULL,              -- 'employee compensation', 'other accruals', 'total'
            amount INTEGER NOT NULL              -- value in millions (signed integer)
        );
        """
    )

    # Populate the table with the figures extracted from the 10-K narrative.
    rows = [
        # opening balances 2010
        ("balance at january 1 2010", "employee compensation", 0),
        ("balance at january 1 2010", "other accruals", 0),
        ("balance at january 1 2010", "total", 0),

        # 2010 accrual established
        ("accrual established 2010", "employee compensation", 27),
        ("accrual established 2010", "other accruals", 39),
        ("accrual established 2010", "total", 66),

        # balance 2010 year-end
        ("balance at december 31 2010", "employee compensation", 27),
        ("balance at december 31 2010", "other accruals", 39),
        ("balance at december 31 2010", "total", 66),

        # 2011 payments (negative numbers represent cash outflow reducing the liability)
        ("payments 2011", "employee compensation", -24),
        ("payments 2011", "other accruals", -36),
        ("payments 2011", "total", -60),

        # 2011 adjustments
        ("adjustments 2011", "employee compensation", 47),
        ("adjustments 2011", "other accruals", -3),
        ("adjustments 2011", "total", 44),

        # balance 2011 year-end
        ("balance at december 31 2011", "employee compensation", 50),
        ("balance at december 31 2011", "other accruals", 0),
        ("balance at december 31 2011", "total", 50),
    ]

    cur.executemany(
        "INSERT INTO avondale_restructuring (period, category, amount) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to save the SQLite DB")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    create_db(conn)
    conn.close()


if __name__ == "__main__":
    main()
