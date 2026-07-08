import argparse
import sqlite3

"""
This script builds a minimal SQLite database that contains exactly the
information required to answer the question:

    "What is the total leased property square footage?"

Only a single table that lists each distribution facility, its square
footage, and whether it is owned or leased is needed for the basic
(non-augmented) environment.

The data inserted correspond 1-to-1 to the values shown in the scenario
(table in the annual report excerpt).
"""

# ---------------------------------------------------------------------------
FACILITIES = [
    # (location, square_footage, status)
    ("frankfort new york ( a )", 924000, "owned"),
    ("franklin kentucky",          833000, "owned"),
    ("pendleton indiana",          764000, "owned"),
    ("macon georgia",              684000, "owned"),
    ("waco texas",                 666000, "owned"),
    ("casa grande arizona",        650000, "owned"),
    ("hagerstown maryland ( b )",  482000, "owned"),
    ("hagerstown maryland ( b )",  309000, "leased"),     # extension centre (leased)
    ("waverly nebraska",           592000, "owned"),
    ("seguin texas ( c )",          71000, "owned"),
    ("lakewood washington",         64000, "leased"),     # leased mixing centre
    ("longview texas ( c )",        63000, "owned"),
]
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS distribution_facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            square_footage INTEGER NOT NULL,
            ownership TEXT NOT NULL         -- "owned" or "leased"
        );
        """
    )

    # Insert rows.
    cur.executemany(
        """
        INSERT INTO distribution_facilities (location, square_footage, ownership)
        VALUES (?, ?, ?);
        """,
        FACILITIES,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to create the SQLite database.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
