import argparse
import sqlite3
from pathlib import Path

# Values from the scenario table
DATA = {
    "valero common stock": {
        "2007-12-31": 100.00,
        "2008-12-31": 31.45,
        "2009-12-31": 25.09,
        "2010-12-31": 35.01,
        "2011-12-31": 32.26,
        "2012-12-31": 53.61,
    },
    "s&p 500": {
        "2007-12-31": 100.00,
        "2008-12-31": 63.00,
        "2009-12-31": 79.67,
        "2010-12-31": 91.67,
        "2011-12-31": 93.61,
        "2012-12-31": 108.59,
    },
    "old peer group": {
        "2007-12-31": 100.00,
        "2008-12-31": 80.98,
        "2009-12-31": 76.54,
        "2010-12-31": 88.41,
        "2011-12-31": 104.33,
        "2012-12-31": 111.11,
    },
    "new peer group": {
        "2007-12-31": 100.00,
        "2008-12-31": 66.27,
        "2009-12-31": 86.87,
        "2010-12-31": 72.84,
        "2011-12-31": 74.70,
        "2012-12-31": 76.89,
    },
}


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS index_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    index_name TEXT NOT NULL,
    valuation_date TEXT NOT NULL,
    value REAL NOT NULL
);
"""

INSERT_SQL = """
INSERT INTO index_values (index_name, valuation_date, value) VALUES (?, ?, ?);
"""

def create_db(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(CREATE_TABLE_SQL)

    # Populate the table
    for index_name, yearly_data in DATA.items():
        for date_str, value in yearly_data.items():
            cur.execute(INSERT_SQL, (index_name.lower(), date_str, value))

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite DB file")
    args = parser.parse_args()

    create_db(args.output)

if __name__ == "__main__":
    main()
