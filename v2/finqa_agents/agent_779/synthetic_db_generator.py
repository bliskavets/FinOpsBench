import argparse
import sqlite3
from pathlib import Path

# Raw performance table extracted from the scenario
# (date, abiomed, nasdaq_composite, nasdaq_medical_equipment)
RAW_DATA = [
    ("2006-03-31", 100, 100, 100),
    ("2007-03-31", 105.89, 103.50, 88.78),
    ("2008-03-31", 101.86, 97.41, 84.26),
    ("2009-03-31", 37.98, 65.33, 46.12),
    ("2010-03-31", 80.00, 102.49, 83.47),
    ("2011-03-31", 112.64, 118.86, 91.35),
]

COMPANIES = {
    1: "abiomed inc",
    2: "nasdaq composite index",
    3: "nasdaq medical equipment sic code 3840-3849",
}

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    # Table describing companies
    cur.execute(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Table with cumulative returns for each company on a particular date
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            company_id INTEGER NOT NULL,
            report_date TEXT NOT NULL, -- ISO date string
            cumulative_return REAL NOT NULL,
            PRIMARY KEY (company_id, report_date),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()
    # Insert companies
    cur.executemany(
        "INSERT INTO companies(company_id, company_name) VALUES (?, ?);",
        COMPANIES.items(),
    )

    # Insert cumulative returns row-wise
    rows_to_insert = []
    for date_str, abiomed, nasdaq_comp, nasdaq_med_eq in RAW_DATA:
        rows_to_insert.extend(
            [
                (1, date_str, abiomed),
                (2, date_str, nasdaq_comp),
                (3, date_str, nasdaq_med_eq),
            ]
        )
    cur.executemany(
        "INSERT INTO cumulative_returns(company_id, report_date, cumulative_return) VALUES (?, ?, ?);",
        rows_to_insert,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Remove existing db if present for idempotency
    if Path(args.output).exists():
        Path(args.output).unlink()

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
