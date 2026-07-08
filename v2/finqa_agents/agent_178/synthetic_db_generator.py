import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic database generator for the five-year cumulative return scenario.
# --------------------------------------------------------------------------------------
# The generated SQLite database is *just enough* to let an agent – through higher level
# tools – retrieve any cumulative-return figure for a given entity and date.
# --------------------------------------------------------------------------------------
# Schema
# -------
# Table: cumulative_returns
#   entity TEXT    -- name of the security / index (lower-cased for uniform look-ups)
#   date   TEXT    -- reporting date in the format ``MM/DD/YYYY``
#   value  REAL    -- value of $100 invested at inception (i.e. cumulative return index)
#
# A unique composite index (entity, date) is added to accelerate look-ups.
# --------------------------------------------------------------------------------------

dates = [
    "12/31/2010",
    "12/31/2011",
    "12/31/2012",
    "12/31/2013",
    "12/31/2014",
    "12/31/2015",
]

raw_data = {
    "united parcel service inc .": [100.00, 103.88, 107.87, 158.07, 171.77, 160.61],
    "standard & poor 2019s 500 index": [100.00, 102.11, 118.43, 156.77, 178.22, 180.67],
    "dow jones transportation average": [100.00, 100.01, 107.49, 151.97, 190.08, 158.23],
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            entity TEXT NOT NULL,
            date   TEXT NOT NULL,
            value  REAL NOT NULL,
            PRIMARY KEY (entity, date)
        );
        """
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_cumret_entity_date ON cumulative_returns(entity, date);"
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    records = []
    for entity, values in raw_data.items():
        for d, v in zip(dates, values):
            records.append((entity.lower(), d, v))
    cur.executemany(
        "INSERT OR REPLACE INTO cumulative_returns(entity, date, value) VALUES (?, ?, ?);",
        records,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists.
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic finance database generated at: {args.output}")


if __name__ == "__main__":
    main()
