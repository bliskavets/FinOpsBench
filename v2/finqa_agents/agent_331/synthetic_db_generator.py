import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# Synthetic DB Generator (Step 2)
# ---------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information required to answer the question:
#   "what percentage of the total exposure net of all collateral has a rating
#    equivalent of a+/a1 to a-/a3?"
#
# We store the *absolute* exposure figures for each ratings bucket for the year
# 2014.  Computing the percentage will later be done by the tools / plan by
# dividing the bucket exposure by the total exposure (both fetched from the
# DB).
# ---------------------------------------------------------------------------

RATING_BUCKETS_2014 = {
    "aaa/aaa to aa-/aa3": 19202,
    "a+/a1 to a-/a3": 13940,
    "bbb+/baa1 to bbb-/baa3": 19008,
    "bb+/ba1 to b-/b3": 6384,
    "ccc+/caa1 and below": 837,
    "total": 59371,
}

def build_database(db_path: str):
    # Remove existing db to start fresh (helpful for repeated runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Single table storing exposures (net of all collateral) by rating bucket & year
    cur.execute(
        """
        CREATE TABLE exposures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rating_bucket TEXT NOT NULL,
            year INTEGER NOT NULL,
            exposure_net_usd INTEGER NOT NULL
        );
        """
    )

    # Populate 2014 data
    for bucket, exposure in RATING_BUCKETS_2014.items():
        cur.execute(
            "INSERT INTO exposures (rating_bucket, year, exposure_net_usd) VALUES (?, 2014, ?);",
            (bucket.lower(), exposure),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB (step 2)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
