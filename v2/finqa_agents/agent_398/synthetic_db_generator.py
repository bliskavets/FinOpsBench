import argparse
import sqlite3
from pathlib import Path

COMPANY_NAME = "Entergy New Orleans, Inc."

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Companies table (a bit of realistic normalization)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )
    # Financial metrics table – holds various yearly metrics for companies
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL,
            unit TEXT DEFAULT 'millions USD',
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert company
    cur.execute("INSERT OR IGNORE INTO companies (name) VALUES (?)", (COMPANY_NAME,))
    company_id = cur.execute("SELECT id FROM companies WHERE name = ?", (COMPANY_NAME,)).fetchone()[0]

    # Essential rows to answer the question
    financial_rows = [
        (company_id, 2015, "net revenue", 293.9),
        (company_id, 2016, "net revenue", 317.2),
    ]

    # A few noise rows to make DB look realistic (not needed for the answer but useful for later complexity)
    noise_rows = [
        (company_id, 2014, "net revenue", 280.0),
        (company_id, 2016, "operating income", 120.3),
        (company_id, 2015, "operating income", 111.1),
    ]

    all_rows = financial_rows + noise_rows
    cur.executemany(
        "INSERT INTO financial_metrics (company_id, year, metric, amount) VALUES (?,?,?,?)",
        all_rows,
    )
    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(output_path)
    create_schema(conn)
    seed_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be stored.")
    args = parser.parse_args()
    main(args.output)