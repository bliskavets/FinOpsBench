import argparse
import sqlite3
import random

"""
This augmented synthetic DB generator builds a richer schema that models companies,
financial reports and individual depreciation line-items.  The target data needed
for answering the question is still present, but it is now hidden among extra
companies, reports, categories and years so that an agent must follow a multi-hop
path to retrieve it.

Schema:

companies(
    id              INTEGER PRIMARY KEY,
    name            TEXT UNIQUE
)

reports(
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER,
    fiscal_year     INTEGER,
    report_type     TEXT,           -- e.g., "Schedule III", "10-K", ...
    FOREIGN KEY(company_id) REFERENCES companies(id)
)

depreciation_records(
    id              INTEGER PRIMARY KEY,
    report_id       INTEGER,
    category        TEXT,           -- "additions", "deductions", etc.
    amount_thousands INTEGER,
    FOREIGN KEY(report_id) REFERENCES reports(id)
)

The values needed for the task correspond to the rows where
    company.name                      = "Federal Realty Investment Trust"
    reports.fiscal_year               IN (2006, 2007)
    depreciation_records.category     = "deductions"
The amounts are 12 807 and 80 258 respectively (absolute values, thousands).
"""

# -----------------------------------------------------------------------------
# Helper functions for creating and populating the DB
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS depreciation_records;
        DROP TABLE IF EXISTS reports;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE reports (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            report_type TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE depreciation_records (
            id               INTEGER PRIMARY KEY,
            report_id        INTEGER NOT NULL,
            category         TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY(report_id) REFERENCES reports(id)
        );
        """
    )
    conn.commit()


def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO companies(name) VALUES (?);", (name,))
    return cur.lastrowid


def insert_report(cur: sqlite3.Cursor, company_id: int, fiscal_year: int, report_type: str) -> int:
    cur.execute(
        "INSERT INTO reports(company_id, fiscal_year, report_type) VALUES (?,?,?);",
        (company_id, fiscal_year, report_type),
    )
    return cur.lastrowid


def insert_depr(cur: sqlite3.Cursor, report_id: int, category: str, amount: int):
    cur.execute(
        "INSERT INTO depreciation_records(report_id, category, amount_thousands) VALUES (?,?,?);",
        (report_id, category, amount),
    )


def populate_key_data(cur: sqlite3.Cursor):
    """Insert the data points required for answering the target question."""
    # 1) Insert our target company
    federal_id = insert_company(cur, "Federal Realty Investment Trust")

    # 2) Create Schedule III reports for 2005-2007
    for yr in (2005, 2006, 2007):
        rpt_id = insert_report(cur, federal_id, yr, "Schedule III")
        # Add both categories so that an agent needs to choose correctly
        if yr == 2005:
            insert_depr(cur, rpt_id, "deductions", 15244)
        elif yr == 2006:
            insert_depr(cur, rpt_id, "deductions", 12807)
        elif yr == 2007:
            insert_depr(cur, rpt_id, "deductions", 80258)
        # Add the matching "additions" row (values from the source, though not required here)
        additions_map = {2005: 83656, 2006: 89564, 2007: 96454}
        insert_depr(cur, rpt_id, "additions", additions_map[yr])


def populate_distractor_data(cur: sqlite3.Cursor):
    """Fill the DB with extra companies, reports and categories to increase complexity."""
    random.seed(42)
    other_companies = [
        "Sunshine Properties LLC",
        "Acme Real Estate Holdings",
        "Midtown Retail Trust",
    ]

    for comp_name in other_companies:
        comp_id = insert_company(cur, comp_name)
        # Create random reports for years 2004-2009, multiple report types.
        for yr in range(2004, 2010):
            for rpt_type in ("10-K", "Schedule III", "Q2 Supplement"):
                if random.random() < 0.4:  # sparsify
                    rpt_id = insert_report(cur, comp_id, yr, rpt_type)
                    # Random categories and values.
                    for category in ("additions", "deductions", "capital_expenditures"):
                        if random.random() < 0.5:
                            amount = random.randint(5_000, 120_000)
                            insert_depr(cur, rpt_id, category, amount)


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the essential data first, then noise
    populate_key_data(cur)
    populate_distractor_data(cur)
    conn.commit()


# -----------------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------------

def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be written",
    )
    args = parser.parse_args()
    main(args.output)
