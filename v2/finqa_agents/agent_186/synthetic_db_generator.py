import argparse
import sqlite3

# Synthetic DB generator for the SIMPLE (non-augmented) setup.
# Only the entities strictly necessary to answer the question are created.
# The question: "what percent of the multi asset value is from the asset allocation and balanced section?"
# Required data:
#   – AUM (assets under management) at year-end 2015 for the category
#     "asset allocation and balanced"  => 185,836 (in millions)
#   – Total multi-asset AUM at year-end 2015                => 376,336 (in millions)
# Storing values in millions makes computations straightforward.
# For maximum clarity the table keeps a single snapshot column (value_2015) that
# corresponds to December 31 2015.

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table. We keep it minimal for now – it will be expanded in the
    # augmented generator.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_aum (
            category TEXT PRIMARY KEY,
            value_2015 REAL -- AUM value at 31-Dec-2015, in millions of USD
        )
        """
    )

    # Insert the two rows that are essential for computing the desired ratio.
    data = [
        ("asset allocation and balanced", 185_836),
        ("multi-asset", 376_336),
    ]
    cur.executemany("INSERT OR REPLACE INTO asset_aum (category, value_2015) VALUES (?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()