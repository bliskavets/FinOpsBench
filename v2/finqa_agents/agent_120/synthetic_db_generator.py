import argparse
import sqlite3
from pathlib import Path

# Values taken from the scenario’s markdown table (amounts are in millions)
DATA = [
    dict(
        year=2002,
        net_sales=1735.9,
        ebit=145.3,  # income before interest and taxes
        interest_expense_net=-67.7,
        income_before_taxes=77.6,
        income_tax=-29.4,
        net_income=48.2,
    ),
    dict(
        year=2003,
        net_sales=1735.5,
        ebit=96.9,
        interest_expense_net=-121.8,
        income_before_taxes=-24.9,
        income_tax=10.5,
        net_income=-14.4,
    ),
    # Extra decoy year to add a little noise
    dict(
        year=2004,
        net_sales=1850.3,
        ebit=120.7,
        interest_expense_net=-30.1,
        income_before_taxes=90.6,
        income_tax=-34.4,
        net_income=56.2,
    ),
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS income_statement (
    year INTEGER PRIMARY KEY,
    net_sales REAL NOT NULL,
    ebit REAL NOT NULL,
    interest_expense_net REAL NOT NULL,
    income_before_taxes REAL NOT NULL,
    income_tax REAL NOT NULL,
    net_income REAL NOT NULL
);
"""

INSERT_SQL = """
INSERT INTO income_statement (
    year,
    net_sales,
    ebit,
    interest_expense_net,
    income_before_taxes,
    income_tax,
    net_income
) VALUES (
    :year,
    :net_sales,
    :ebit,
    :interest_expense_net,
    :income_before_taxes,
    :income_tax,
    :net_income
);
"""

def generate_db(output_path: Path):
    # Remove existing db if present to ensure idempotence
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Populate data rows
    cur.executemany(INSERT_SQL, DATA)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create")
    args = parser.parse_args()

    output_path = Path(args.output)
    generate_db(output_path)

if __name__ == "__main__":
    main()
