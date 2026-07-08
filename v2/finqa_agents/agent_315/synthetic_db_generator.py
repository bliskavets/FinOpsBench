import argparse
import sqlite3
import os


def create_connection(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A single table sufficient to compute the effective tax rate
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS earnings_effects (
            clause_id TEXT PRIMARY KEY,
            effect_type TEXT,                 -- 'increased' or 'decreased'
            before_tax REAL NOT NULL,         -- $ millions before tax
            after_tax  REAL NOT NULL,         -- $ millions after tax
            description TEXT                  -- free-form narrative
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        ("a", "increased", 173.0, 113.0, "Combined items increased earnings from continuing operations."),
        ("b", "decreased", 215.0, 154.0, "Combined items decreased earnings, scenario footnote b."),
        ("c", "decreased", 153.0, 102.0, "Combined items decreased earnings, scenario footnote c."),
        ("d", "decreased", 1112.0, 632.0, "Combined items decreased earnings, scenario footnote d."),
        ("e", "decreased", 973.0, 651.0, "Combined items decreased earnings, scenario footnote e."),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO earnings_effects (clause_id, effect_type, before_tax, after_tax, description)
        VALUES (?, ?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic MD&A finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
