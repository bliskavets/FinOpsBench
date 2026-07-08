import argparse
import sqlite3

# Data derived from the scenario table (cumulative total return, assuming 100 invested 12/31/02)
DATA = {
    "e*trade financial corporation": {
        "12/02": 100.00,
        "12/03": 260.29,
        "12/04": 307.61,
        "12/05": 429.22,
        "12/06": 461.32,
        "12/07": 73.05,
    },
    "s&p 500": {
        "12/02": 100.00,
        "12/03": 128.68,
        "12/04": 142.69,
        "12/05": 149.70,
        "12/06": 173.34,
        "12/07": 182.87,
    },
    "s&p super cap diversified financials": {
        "12/02": 100.00,
        "12/03": 139.29,
        "12/04": 156.28,
        "12/05": 170.89,
        "12/06": 211.13,
        "12/07": 176.62,
    }
}

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS performance_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            date_code TEXT NOT NULL,
            cumulative_return REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    for company, entries in DATA.items():
        for date_code, cumul in entries.items():
            cur.execute(
                "INSERT INTO performance_returns (company, date_code, cumulative_return) VALUES (?, ?, ?);",
                (company.lower(), date_code, cumul),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB should be saved")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        insert_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
