import argparse
import sqlite3
from pathlib import Path

# Raw data mirroring the markdown table contained in the scenario
RAW_DATA = {
    "fidelity national information services inc .": {
        "12/07": 100.00,
        "12/08": 70.08,
        "12/09": 101.93,
        "12/10": 120.01,
        "12/11": 117.34,
        "12/12": 157.38,
    },
    "s&p 500": {
        "12/07": 100.00,
        "12/08": 63.00,
        "12/09": 79.67,
        "12/10": 91.67,
        "12/11": 93.61,
        "12/12": 108.59,
    },
    "s&p supercap data processing & outsourced services": {
        "12/07": 100.00,
        "12/08": 68.26,
        "12/09": 99.41,
        "12/10": 97.33,
        "12/11": 118.68,
        "12/12": 151.90,
    },
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table of companies
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Table of cumulative index values reported for each year end.
    cur.execute(
        """
        CREATE TABLE shareholder_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            period TEXT NOT NULL,
            index_value REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert companies first, keeping track of generated IDs
    company_id_map = {}
    for comp in RAW_DATA.keys():
        cur.execute("INSERT INTO companies (name) VALUES (?)", (comp,))
        company_id_map[comp] = cur.lastrowid

    # Insert yearly/period returns for each company
    for comp, periods in RAW_DATA.items():
        cid = company_id_map[comp]
        for period, val in periods.items():
            cur.execute(
                "INSERT INTO shareholder_returns (company_id, period, index_value) VALUES (?, ?, ?)",
                (cid, period, val),
            )
    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()
    main(args.output)
