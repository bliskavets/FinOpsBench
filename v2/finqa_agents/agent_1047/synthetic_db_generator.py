import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator for Finance Scenario
# -----------------------------------------------------------------------------
# The script creates a small SQLite database that stores cumulative total
# shareholder return values for several entities (Apple Inc. and a few indices)
# over a six-year horizon (FY-end September 30, 2008-2013).
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create the tables needed for the scenario."""
    cur = conn.cursor()

    # Table storing yearly cumulative shareholder return values (dividends reinvested)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_cumulative_return (
            company            TEXT NOT NULL,
            fiscal_year_end    INTEGER NOT NULL,
            cumulative_value   REAL    NOT NULL,
            PRIMARY KEY (company, fiscal_year_end)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data required to answer the question, plus some noise."""
    cur = conn.cursor()

    # Data for Apple Inc. (values are the dollar value of $100 invested on 9/30/08)
    apple_data = [
        ("apple inc.", 2008, 100.0),
        ("apple inc.", 2009, 163.0),
        ("apple inc.", 2010, 250.0),
        ("apple inc.", 2011, 335.0),
        ("apple inc.", 2012, 589.0),
        ("apple inc.", 2013, 431.0),
    ]

    # Data for other reference indices (noise / decoys)
    sp500_data = [
        ("s&p 500 index", 2008, 100.0),
        ("s&p 500 index", 2009, 93.0),
        ("s&p 500 index", 2010, 103.0),
        ("s&p 500 index", 2011, 104.0),
        ("s&p 500 index", 2012, 135.0),
        ("s&p 500 index", 2013, 161.0),
    ]

    hw_index_data = [
        ("s&p computer hardware index", 2008, 100.0),
        ("s&p computer hardware index", 2009, 118.0),
        ("s&p computer hardware index", 2010, 140.0),
        ("s&p computer hardware index", 2011, 159.0),
        ("s&p computer hardware index", 2012, 255.0),
        ("s&p computer hardware index", 2013, 197.0),
    ]

    tech_supersector_data = [
        ("dow jones us technology supersector index", 2008, 100.0),
        ("dow jones us technology supersector index", 2009, 111.0),
        ("dow jones us technology supersector index", 2010, 124.0),
        ("dow jones us technology supersector index", 2011, 128.0),
        ("dow jones us technology supersector index", 2012, 166.0),
        ("dow jones us technology supersector index", 2013, 175.0),
    ]

    all_rows = apple_data + sp500_data + hw_index_data + tech_supersector_data

    cur.executemany(
        """INSERT OR REPLACE INTO yearly_cumulative_return
           (company, fiscal_year_end, cumulative_value)
           VALUES (?, ?, ?);""",
        all_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
