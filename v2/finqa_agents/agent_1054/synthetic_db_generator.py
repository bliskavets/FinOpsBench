import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic database generator for the Adobe/Marketo acquisition scenario.
# -----------------------------------------------------------------------------
# The generated SQLite database will hold only the information that is required
# to compute the yearly amortisation expense for each identifiable intangible
# asset that is amortised on a straight-line basis.
#
# Schema
# ======
# 1. intangible_assets
#      asset_name TEXT PRIMARY KEY
#      amount_in_thousands INTEGER   -- acquisition fair value (in $000)
#      useful_life_years  INTEGER    -- weighted-average useful life
#
# Only rows relevant to the scenario are inserted.  Storing the numbers in
# thousands keeps them exactly as shown in the original filing and simplifies
# later arithmetic.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            asset_name TEXT PRIMARY KEY,
            amount_in_thousands INTEGER NOT NULL,
            useful_life_years  INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data that mirrors the SEC filing excerpt."""
    data = [
        ("customer contracts and relationships", 576_900, 11),
        ("purchased technology",                444_500, 7),
        ("backlog",                              105_800, 2),
        ("non-competition agreements",            12_100, 2),
        ("trademarks",                           328_500, 9),
        # The rows below are left with NULL useful life because they are not
        # amortisable, but we still record them for completeness.
        ("total identifiable intangible assets", 1_467_800, None),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT OR REPLACE INTO intangible_assets
            (asset_name, amount_in_thousands, useful_life_years)
            VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database file to create")
    args = parser.parse_args()

    main(args.output)
