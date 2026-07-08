import argparse
import sqlite3
from pathlib import Path

"""
This augmented DB generator intentionally makes the data model
significantly richer than the minimal schema that is strictly required
for answering the task.  
The core information (future capital-lease payments and the percentage
that relates to locomotives) is still present, but it is now embedded
in a multi-table schema together with distracting, non-essential data.
"""


def create_schema_and_seed(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Clean slate – drop any existing objects so the script is idempotent
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS lease_payments;
        DROP TABLE IF EXISTS lease_asset_mix;
        DROP TABLE IF EXISTS exchange_rates;   -- completely irrelevant noise
        """
    )

    # ------------------------------------------------------------------
    # 1) Normalised schedule of minimum lease payments (in millions)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE lease_payments (
            lease_type      TEXT NOT NULL,           -- 'operating' / 'capital' / etc.
            year_bucket     TEXT NOT NULL,           -- e.g. '2014', 'later_years'
            amount_millions REAL NOT NULL,
            PRIMARY KEY (lease_type, year_bucket)
        );
        """
    )

    # Populate ALL the rows from the disclosure, both operating and capital
    lease_payment_rows = [
        # Capital-lease buckets (these are the numbers that matter for the task)
        ("capital", "2014", 272),
        ("capital", "2015", 260),
        ("capital", "2016", 239),
        ("capital", "2017", 247),
        ("capital", "2018", 225),
        ("capital", "later_years", 957),
        # Operating-lease buckets (distractor information)
        ("operating", "2014", 512),
        ("operating", "2015", 477),
        ("operating", "2016", 438),
        ("operating", "2017", 400),
        ("operating", "2018", 332),
        ("operating", "later_years", 1_907),
    ]
    cur.executemany(
        "INSERT INTO lease_payments (lease_type, year_bucket, amount_millions) VALUES (?,?,?);",
        lease_payment_rows,
    )

    # ------------------------------------------------------------------
    # 2) Mapping from lease-type to asset mix percentages
    # ------------------------------------------------------------------
    #    The row that matters is ('capital', 'locomotives') = 94.0.
    #    We purposely add other rows to increase the amount of noise.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE lease_asset_mix (
            lease_type     TEXT NOT NULL,
            asset_category TEXT NOT NULL,
            allocation_percent REAL NOT NULL,     -- e.g. 94.0 means 94%
            PRIMARY KEY (lease_type, asset_category)
        );
        """
    )

    asset_mix_rows = [
        # Capital-lease mix (only one figure is needed for the answer; others are distractors)
        ("capital", "locomotives", 94.0),
        ("capital", "freight_cars", 3.0),
        ("capital", "buildings", 3.0),
        # Operating-lease mix (pure noise)
        ("operating", "locomotives", 15.0),
        ("operating", "railcars", 45.0),
        ("operating", "offices", 40.0),
    ]
    cur.executemany(
        "INSERT INTO lease_asset_mix (lease_type, asset_category, allocation_percent) VALUES (?,?,?);",
        asset_mix_rows,
    )

    # ------------------------------------------------------------------
    # 3) A completely irrelevant table to act as an attractive nuisance
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE exchange_rates (
            currency TEXT PRIMARY KEY,
            usd_rate REAL NOT NULL
        );
        """
    )
    cur.executemany(
        "INSERT INTO exchange_rates (currency, usd_rate) VALUES (?,?);",
        [("EUR", 1.12), ("JPY", 0.0091)],
    )

    conn.commit()


# ----------------------------------------------------------------------
# Entry point so the script can be invoked as a standalone module
# ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database containing lease disclosures.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema_and_seed(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
