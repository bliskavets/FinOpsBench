import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic DB Generator (minimal version)
# -----------------------------------------------------------------------------
# The goal of this generator is to create the SMALLEST set of tables that still
# makes it possible to answer the question:
#   "considering the years 2015-2016 , how bigger is the growth of the third-
#   party sales for the engineered products and solutions segment in comparison
#   with the transportation and construction solutions one?"
#
# To answer the question we need two pieces of information:
#   1) Growth of third-party sales (2016 vs 2015) for the *Engineered Products
#      & Solutions* (EPS) segment.  In the narrative this growth is given
#      directly as 7 %.
#   2) Growth of third-party sales (2016 vs 2015) for the *Transportation &
#      Construction Solutions* (TCS) segment.  We will derive this from the
#      actual sales figures that appear in the source text:
#         2015 -> $1 882
#         2016 -> $1 802
#      Growth = (1 802 – 1 882) / 1 882 ≈ -4.26 %.
#
# Minimal schema:
#   segments(id INTEGER PK, name TEXT)
#   narrative_growth(segment_id INTEGER, year_from INTEGER, year_to INTEGER,
#                    growth_percent REAL)
#   sales(segment_id INTEGER, year INTEGER, third_party_sales REAL)
# Only the rows strictly necessary for the calculation are inserted.
# -----------------------------------------------------------------------------

def create_schema(con):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id     INTEGER PRIMARY KEY,
            name   TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS narrative_growth (
            segment_id     INTEGER NOT NULL,
            year_from      INTEGER NOT NULL,
            year_to        INTEGER NOT NULL,
            growth_percent REAL    NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            segment_id         INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            third_party_sales  REAL    NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )
    con.commit()


def populate_data(con):
    cur = con.cursor()

    # Insert segments
    cur.execute("INSERT OR IGNORE INTO segments(id, name) VALUES (?, ?)", (1, "Engineered Products and Solutions"))
    cur.execute("INSERT OR IGNORE INTO segments(id, name) VALUES (?, ?)", (2, "Transportation and Construction Solutions"))

    # Narrative growth: Engineered Products & Solutions 2015→2016 = +7 %
    cur.execute(
        """
        INSERT INTO narrative_growth (segment_id, year_from, year_to, growth_percent)
        VALUES (?, ?, ?, ?)
        """,
        (1, 2015, 2016, 7.0),
    )

    # Raw sales numbers for Transportation & Construction Solutions
    sales_rows = [
        (2, 2015, 1882.0),  # in million USD (scale irrelevant for pct calc)
        (2, 2016, 1802.0),
    ]
    cur.executemany(
        "INSERT INTO sales (segment_id, year, third_party_sales) VALUES (?, ?, ?)",
        sales_rows,
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    con = sqlite3.connect(args.output)

    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
