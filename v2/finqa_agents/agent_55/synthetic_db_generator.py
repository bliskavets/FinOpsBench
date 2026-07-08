import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic database generator (STEP 2)
# --------------------------------------------------------------------------------------
# The goal of this script is to create a minimal SQLite data set that contains exactly
# the information required to answer the question:
# "What was the difference in cumulative total return for the five-year period ending
#  12/31/07 between A. O. Smith Corp and the S&P SmallCap 600 Index?"
#
# The database consists of a single table – "cumulative_returns" – that stores the
# cumulative total return (indexed to 100 at the starting period) for each tracked
# company / index at the relevant reporting dates.
#
# Table schema:
#   cumulative_returns(
#       entity TEXT,       -- the company / index name
#       report_date TEXT,  -- the statement date in ISO format YYYY-MM-DD
#       cum_return REAL    -- cumulative return (index = 100 at t0)
#   )
#
# Although the target calculation uses only the 12-31-2007 values for two entities, we
# populate the table with the full five-year history for all three entities mentioned
# in the scenario so that later steps (augmentation, tool creation) can build on this
# rich but compact data source.
# --------------------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop the table if it already exists for idempotency during local testing
    cur.execute("DROP TABLE IF EXISTS cumulative_returns")

    # Create table
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            entity TEXT NOT NULL,
            report_date TEXT NOT NULL,
            cum_return REAL NOT NULL,
            PRIMARY KEY (entity, report_date)
        )
        """
    )

    # Helper: insert a single record
    def add(entity: str, date: str, value: float):
        cur.execute(
            "INSERT INTO cumulative_returns (entity, report_date, cum_return) VALUES (?,?,?)",
            (entity.lower(), date, value),
        )

    # Raw data from the scenario table
    data_by_entity = {
        "a o smith corp": {
            "2002-12-31": 100.00,
            "2003-12-31": 132.23,
            "2004-12-31": 115.36,
            "2005-12-31": 138.20,
            "2006-12-31": 150.26,
            "2007-12-31": 142.72,
        },
        "s&p smallcap 600 index": {
            "2002-12-31": 100.00,
            "2003-12-31": 138.79,
            "2004-12-31": 170.22,
            "2005-12-31": 183.30,
            "2006-12-31": 211.01,
            "2007-12-31": 210.39,
        },
        "s&p 600 electrical equipment": {
            "2002-12-31": 100.00,
            "2003-12-31": 126.12,
            "2004-12-31": 152.18,
            "2005-12-31": 169.07,
            "2006-12-31": 228.83,
            "2007-12-31": 253.33,
        },
    }

    # Populate table
    for entity, series in data_by_entity.items():
        for date, value in series.items():
            add(entity, date, value)

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    # Ensure directory exists
    out_path = Path(args.output)
    if not out_path.parent.exists():
        out_path.parent.mkdir(parents=True, exist_ok=True)

    # Create the database
    conn = sqlite3.connect(out_path)
    build_db(conn)
    conn.close()


if __name__ == "__main__":
    main()
