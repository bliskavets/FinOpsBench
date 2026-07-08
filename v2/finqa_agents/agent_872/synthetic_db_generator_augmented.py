import argparse
import os
import sqlite3

"""Synthetic *augmented* database generator for the Entergy Wholesale Commodities
net-revenue scenario.

This version expands the minimal schema used in the first part of the task to make
reasoning more challenging.  Several extra tables, records, and irrelevant data are
introduced so that an autonomous agent must pick an appropriate path through the
available abstractions.

Schema (Augmented)
------------------
1. companies
   -----------
   company_id       INTEGER PRIMARY KEY AUTOINCREMENT
   company_name     TEXT UNIQUE

2. financial_statements
   --------------------
   statement_id     INTEGER PRIMARY KEY AUTOINCREMENT
   company_id       INTEGER                 -- FK → companies
   year             INTEGER                
   statement_type   TEXT                    -- e.g. "net_revenue", "ebitda" …
   version          TEXT                    -- e.g. "reported", "pro-forma" …
   value_millions   INTEGER                

3. statement_adjustments
   ---------------------
   adjustment_id    INTEGER PRIMARY KEY AUTOINCREMENT
   statement_id     INTEGER                -- FK → financial_statements
   description      TEXT
   amount_millions  INTEGER                -- signed contribution

4. quarterly_noise  (completely irrelevant to the current task; a red herring)
   ----------------
   id               INTEGER PRIMARY KEY AUTOINCREMENT
   company_id       INTEGER
   fiscal_quarter   TEXT                   -- e.g. "Q1-2016"
   metric           TEXT                   -- e.g. "temperature_variance"
   value            REAL

Only a subset of the data is relevant for answering the focal question:
    "What would 2016 net revenue have been if there wasn’t a gain from the
     FitzPatrick reimbursement agreement?"

Nevertheless, additional rows are inserted so that the agent faces distractors.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name  TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            statement_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER,
            year            INTEGER,
            statement_type  TEXT,
            version         TEXT,
            value_millions  INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS statement_adjustments (
            adjustment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id     INTEGER,
            description      TEXT,
            amount_millions  INTEGER,
            FOREIGN KEY (statement_id) REFERENCES financial_statements(statement_id)
        );
        """
    )

    # Totally irrelevant noise — included only to mislead naïve agents
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_noise (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER,
            fiscal_quarter  TEXT,
            metric          TEXT,
            value           REAL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO companies (company_name) VALUES (?);", (name,))
    return cur.lastrowid


def insert_statement(cur: sqlite3.Cursor, company_id: int, year: int, st_type: str,
                     version: str, value: int) -> int:
    cur.execute(
        """
        INSERT INTO financial_statements (company_id, year, statement_type, version, value_millions)
        VALUES (?, ?, ?, ?, ?);
        """,
        (company_id, year, st_type, version, value),
    )
    return cur.lastrowid


def insert_adjustments(cur: sqlite3.Cursor, statement_id: int, rows: list[tuple[str, int]]):
    cur.executemany(
        """
        INSERT INTO statement_adjustments (statement_id, description, amount_millions)
        VALUES (?, ?, ?);
        """,
        [(statement_id, desc, amt) for desc, amt in rows],
    )


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Two companies: the real one plus a distractor
    entergy_id = insert_company(cur, "Entergy Wholesale Commodities")
    distractor_id = insert_company(cur, "Decoy Energy Corp")  # decoy

    # 2. Financial statements ------------------------------------------------
    #    For Entergy: 2015 and 2016 reported net revenue, plus a pro-forma version
    stmt_2015_rep = insert_statement(cur, entergy_id, 2015, "net_revenue", "reported", 1666)
    stmt_2016_rep = insert_statement(cur, entergy_id, 2016, "net_revenue", "reported", 1542)
    stmt_2016_pro = insert_statement(cur, entergy_id, 2016, "net_revenue", "pro-forma", 1580)  # decoy

    #    Decoy company statements (irrelevant)
    insert_statement(cur, distractor_id, 2016, "net_revenue", "reported", 2740)

    # 3. Adjustments for the 2016 *reported* statement (the one we care about)
    adjustments_2016 = [
        ("FitzPatrick reimbursement agreement", 41),
        ("Nuclear realized price changes", -149),
        ("Rhode Island State Energy Center", -44),
        ("Nuclear volume", -36),
        ("Nuclear fuel expenses", 68),
        ("Other", -4),
    ]
    insert_adjustments(cur, stmt_2016_rep, adjustments_2016)

    # 4. Additional irrelevant adjustments for the pro-forma statement
    insert_adjustments(cur, stmt_2016_pro, [
        ("Tax restructuring", 25),
        ("Severance costs", -10),
    ])

    # 5. Populate quarterly_noise with random irrelevant rows
    noise_rows = [
        (entergy_id, "Q1-2016", "temperature_variance", 1.3),
        (entergy_id, "Q2-2016", "fuel_price_spread", -2.1),
        (distractor_id, "Q3-2016", "wind_speed", 0.7),
    ]
    cur.executemany(
        """
        INSERT INTO quarterly_noise (company_id, fiscal_quarter, metric, value)
        VALUES (?, ?, ?, ?);
        """,
        noise_rows,
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    # Ensure fresh DB on every run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path to the SQLite database to be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
