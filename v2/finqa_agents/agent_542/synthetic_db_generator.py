import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator for International TV Network Subscribers
# -----------------------------------------------------------------------------
# This script builds the *minimal* database required to answer the question:
#   "How many combined subscribers and viewers in millions do the top 2 pay
#    distributed television services Discovery HD World and Dkiss have?"
# -----------------------------------------------------------------------------
# Schema (only what is strictly necessary):
#   tv_services(
#       id INTEGER PRIMARY KEY AUTOINCREMENT,
#       name TEXT UNIQUE NOT NULL,
#       distribution_type TEXT NOT NULL,   -- e.g. 'pay', 'fta', 'broadcast'
#       subs_viewers_mln INTEGER NOT NULL  -- subscribers / viewers in millions
#   )
# -----------------------------------------------------------------------------

DATA_ROWS = [
    ("quest", "fta", 66),
    ("dsport", "fta", 43),
    ("nordic broadcast networks (a)", "broadcast", 34),
    ("quest red", "fta", 27),
    ("giallo", "fta", 25),
    ("frisbee", "fta", 25),
    ("focus", "fta", 25),
    ("k2", "fta", 25),
    ("nove", "fta", 25),
    ("discovery hd world", "pay", 17),
    ("dkiss", "pay", 15),
    ("shed", "pay", 12),
    ("discovery hd theater", "pay", 11),
    ("discovery history", "pay", 10),
    ("discovery civilization", "pay", 8),
    ("discovery world", "pay", 6),
    ("discovery en espanol (u.s.)", "pay", 6),
    ("discovery familia (u.s.)", "pay", 6),
    ("discovery historia", "pay", 6),
]


def build_database(db_path: str):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to allow repeatability
    cur.execute("DROP TABLE IF EXISTS tv_services;")

    # Create the minimal table
    cur.execute(
        """
        CREATE TABLE tv_services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            distribution_type TEXT NOT NULL,
            subs_viewers_mln INTEGER NOT NULL
        );
        """
    )

    # Insert data
    cur.executemany(
        "INSERT INTO tv_services (name, distribution_type, subs_viewers_mln) VALUES (?, ?, ?);",
        DATA_ROWS,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")