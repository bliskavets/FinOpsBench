import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB generator for the "Apple vs. S&P IT index" scenario
# -----------------------------------------------------------------------------
# The goal of this script is to create a small SQLite database that stores the
# cumulative total shareholder return (dividend-reinvested) for several market
# benchmarks over time.  The question we ultimately want to answer is whether
# Apple outperformed the S&P Information Technology Index in September 2018.
# -----------------------------------------------------------------------------

# Raw data copied from the markdown table in the scenario description.
# We keep all years although only 2018 is strictly required – this will allow
# us to add more complex reasoning chains later if desired.
DATA = {
    "apple inc .": {
        "september2013": 100.0,
        "september2014": 149.0,
        "september2015": 173.0,
        "september2016": 174.0,
        "september2017": 242.0,
        "september2018": 359.0,
    },
    "s&p 500 index": {
        "september2013": 100.0,
        "september2014": 120.0,
        "september2015": 119.0,
        "september2016": 137.0,
        "september2017": 163.0,
        "september2018": 192.0,
    },
    "s&p information technology index": {
        "september2013": 100.0,
        "september2014": 129.0,
        "september2015": 132.0,
        "september2016": 162.0,
        "september2017": 209.0,
        "september2018": 275.0,
    },
    "dow jones u.s . technology supersector index": {
        "september2013": 100.0,
        "september2014": 130.0,
        "september2015": 130.0,
        "september2016": 159.0,
        "september2017": 203.0,
        "september2018": 266.0,
    },
}


def create_schema(con: sqlite3.Connection):
    """Create the tables necessary for the scenario."""
    cur = con.cursor()

    # One table with one row per entity-date combination so that queries can
    # filter by entity and date.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shareholder_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            date_label TEXT NOT NULL,
            cumulative_total_return REAL NOT NULL,
            UNIQUE(entity, date_label)
        )
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    """Insert the hard-coded synthetic data into the DB."""
    cur = con.cursor()
    rows = []
    for entity, yearly_data in DATA.items():
        for date_label, value in yearly_data.items():
            rows.append((entity, date_label, value))

    cur.executemany(
        "INSERT OR IGNORE INTO shareholder_returns (entity, date_label, cumulative_total_return) VALUES (?,?,?)",
        rows,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the Apple performance scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the output SQLite database file")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh each time
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(str(db_path))
    try:
        create_schema(con)
        populate_data(con)
        print(f"Synthetic database created at {db_path.resolve()}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
