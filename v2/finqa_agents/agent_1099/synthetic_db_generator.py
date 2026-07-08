import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic database generator
# -----------------------------------------------------------------------------
# This script creates a minimal sqlite database that contains exactly the
# information required to compute the 2005 operating income return for the
# "performance and applied coatings" business segment.  
#
# Schema outline:
# 1. segments(id INTEGER PRIMARY KEY, name TEXT UNIQUE)
# 2. financials(id INTEGER PRIMARY KEY,
#               segment_id INTEGER REFERENCES segments(id),
#               year INTEGER,
#               net_sales_millions REAL,      -- consolidated net sales
#               segment_income_millions REAL  -- operating/segment income
# )
#
# The "operating income return" can be computed as
#    segment_income_millions / net_sales_millions * 100
# -----------------------------------------------------------------------------

SEGMENTS = [
    "industrial coatings",
    "performance and applied coatings",
    "optical and specialty materials",
    "commodity chemicals",
    "glass",
]

# (segment_name, year, net_sales_millions, segment_income_millions)
FINANCIAL_ROWS = [
    ("industrial coatings", 2005, 2921, 284),
    ("performance and applied coatings", 2005, 2668, 464),
    ("optical and specialty materials", 2005, 867, 158),
    ("commodity chemicals", 2005, 1531, 313),
    ("glass", 2005, 2214, 123),

    # Additional 2004 data (noise / extra)
    ("industrial coatings", 2004, 2818, 338),
    ("performance and applied coatings", 2004, 2478, 451),
    ("optical and specialty materials", 2004, 805, 186),
    ("commodity chemicals", 2004, 1229, 113),
    ("glass", 2004, 2183, 166),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            net_sales_millions REAL NOT NULL,
            segment_income_millions REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert segments and keep mapping
    seg_id_map = {}
    for name in SEGMENTS:
        cur.execute("INSERT INTO segments (name) VALUES (?)", (name,))
        seg_id_map[name] = cur.lastrowid

    # Insert financial rows
    for name, year, net_sales, seg_income in FINANCIAL_ROWS:
        cur.execute(
            """
            INSERT INTO financials (segment_id, year, net_sales_millions, segment_income_millions)
            VALUES (?, ?, ?, ?)
            """,
            (seg_id_map[name], year, net_sales, seg_income),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    if db_path.exists():
        db_path.unlink()  # remove old db if exists to guarantee fresh build

    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic finance database created at {db_path}")


if __name__ == "__main__":
    main()