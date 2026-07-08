import argparse
import sqlite3
from pathlib import Path

"""
This generator creates a *richer* synthetic SQLite database than the original
simple version.  We intentionally add indirection (multiple tables and extra
companies/years) so that retrieving the information necessary to compute the
2002 operating margin for PCA requires more reasoning / hops.

Schema overview
---------------
companies                 : master data for every company in the database
financial_facts           : individual numeric facts (net_sales, ebit, …)

Only a handful of facts are **actually** required for the answer, but many
additional rows & even a second company are inserted to increase the search
space and potential distractors for an automated agent.
"""

# ----------------------------------------------------------------------------
#   SCHEMA DEFINITIONS
# ----------------------------------------------------------------------------
SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT    NOT NULL UNIQUE,
    name   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS financial_facts (
    company_id  INTEGER NOT NULL,
    year        INTEGER NOT NULL,
    fact        TEXT    NOT NULL,
    value       REAL    NOT NULL,
    PRIMARY KEY (company_id, year, fact),
    FOREIGN KEY (company_id) REFERENCES companies(id)
);
"""

# ----------------------------------------------------------------------------
#   DATA SETUP – "PCA" is the company from the scenario
# ----------------------------------------------------------------------------
PCA_FIN_DATA = [
    # year, net_sales, ebit
    (2002, 1735.9, 145.3),
    (2003, 1735.5, 96.9),
    (2004, 1850.3, 120.7),  # decoy year – irrelevant for the query
    (2005, 1901.2, 132.4),  # more noise
]

# A completely irrelevant second company to add more rows / noise
ACME_FIN_DATA = [
    (2002,  987.6,  54.1),
    (2003, 1021.4,  60.3),
    (2004, 1100.0,  70.0),
    (2005, 1150.5,  72.8),
]

# ----------------------------------------------------------------------------
#   SQL HELPERS
# ----------------------------------------------------------------------------
INSERT_COMPANY_SQL = """
INSERT INTO companies (ticker, name) VALUES (?, ?)"""

INSERT_FACT_SQL = """
INSERT INTO financial_facts (company_id, year, fact, value)
VALUES (:company_id, :year, :fact, :value)"""


def _populate_company(cur: sqlite3.Cursor, ticker: str, name: str, yearly_data):
    """Insert a company row and its yearly financial facts."""
    cur.execute(INSERT_COMPANY_SQL, (ticker, name))
    company_id = cur.lastrowid

    rows_to_insert = []
    for (year, net_sales, ebit) in yearly_data:
        # Core facts required to compute operating margin
        rows_to_insert.extend([
            dict(company_id=company_id, year=year, fact="net_sales", value=net_sales),
            dict(company_id=company_id, year=year, fact="ebit", value=ebit),
        ])
        # Some extra decoy facts (gross_profit, operating_expenses) to add noise
        operating_expenses = net_sales - ebit  # crudely inferred, *not* exact real numbers
        gross_profit = ebit * 1.4              # arbitrary value – irrelevant
        rows_to_insert.extend([
            dict(company_id=company_id, year=year, fact="operating_expenses", value=operating_expenses),
            dict(company_id=company_id, year=year, fact="gross_profit", value=gross_profit),
        ])

    cur.executemany(INSERT_FACT_SQL, rows_to_insert)


# ----------------------------------------------------------------------------
#   MAIN GENERATOR LOGIC
# ----------------------------------------------------------------------------

def generate_augmented_db(output_path: Path):
    if output_path.exists():
        output_path.unlink()  # always start fresh for deterministic results

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Populate companies & their facts
    _populate_company(cur, ticker="PCA",  name="Packaging Corporation of America", yearly_data=PCA_FIN_DATA)
    _populate_company(cur, ticker="ACME", name="Acme Manufacturing Co.",        yearly_data=ACME_FIN_DATA)

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
#   CLI
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    generate_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
