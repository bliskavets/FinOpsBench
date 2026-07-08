import argparse
import os
import random
import sqlite3

"""
This script builds a *richer* synthetic SQLite database modelling several
financial statement schedules for multiple large broker-dealers.  The extra
schema complexity and the presence of irrelevant rows are meant to distract an
LLM based agent.  Nevertheless, the information required to answer the
question – the TOTAL gain/(loss) on financial assets & liabilities measured at
fair value under the fair-value-option ("FVO total") for Goldman Sachs in 2017
and 2018 – is still present and can be recovered in a few hops.

Schema overview
---------------
companies
    company_id  INTEGER PRIMARY KEY
    name        TEXT UNIQUE

statements
    statement_id   INTEGER PRIMARY KEY
    company_id     INTEGER            – FK companies(company_id)
    year           INTEGER
    statement_type TEXT               – e.g.  'FVO_TOTAL', 'INCOME', ...

fvo_components  (fine-grained line items; **distractor** for this task)
    statement_id   INTEGER  – FK statements(statement_id)
    line_item      TEXT
    amount         INTEGER  – in millions

yearly_totals_fvo  (what we actually need)
    company_id     INTEGER  – FK companies(company_id)
    year           INTEGER
    total_amount   INTEGER  – signed, in millions

misc_transactions  (completely irrelevant noise)
    txn_id         INTEGER PRIMARY KEY
    company_id     INTEGER
    txn_date       TEXT
    pnl            REAL
"""

# ----------------------------- core builder ----------------------------- #

def _random_amount():
    """Helper producing a plausible but irrelevant P&L value."""
    return random.randint(-6000, 6000)


def build_database(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE statements (
            statement_id INTEGER PRIMARY KEY,
            company_id INTEGER,
            year INTEGER,
            statement_type TEXT,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE fvo_components (
            statement_id INTEGER,
            line_item TEXT,
            amount INTEGER,
            FOREIGN KEY(statement_id) REFERENCES statements(statement_id)
        );

        CREATE TABLE yearly_totals_fvo (
            company_id INTEGER,
            year INTEGER,
            total_amount INTEGER,
            PRIMARY KEY(company_id, year),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE misc_transactions (
            txn_id INTEGER PRIMARY KEY,
            company_id INTEGER,
            txn_date TEXT,
            pnl REAL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    # ------------------------- populate companies ----------------------- #
    companies = [(1, "Goldman Sachs"), (2, "Morgan Stanley"), (3, "Citi")]
    cur.executemany("INSERT INTO companies(company_id, name) VALUES(?, ?)", companies)

    # --------------------- populate yearly_totals_fvo ------------------- #
    gs_history = [
        (2010, -2908),
        (2011, 3698),
        (2012, -4063),
        (2013, 1200),
        (2014, 5000),
        (2015, -1000),
        (2016, 2500),
        (2017, 3000),       # << key row
        (2018, -4761),      # << key row
        (2019, _random_amount()),
        (2020, _random_amount()),
    ]
    ms_history = [(yr, _random_amount()) for yr in range(2010, 2021)]
    citi_history = [(yr, _random_amount()) for yr in range(2005, 2021)]

    # Insert
    cur.executemany(
        "INSERT INTO yearly_totals_fvo(company_id, year, total_amount) VALUES(1, ?, ?)",
        gs_history,
    )
    cur.executemany(
        "INSERT INTO yearly_totals_fvo(company_id, year, total_amount) VALUES(2, ?, ?)",
        ms_history,
    )
    cur.executemany(
        "INSERT INTO yearly_totals_fvo(company_id, year, total_amount) VALUES(3, ?, ?)",
        citi_history,
    )

    # --------------------- populate statements & components ------------- #
    # For each yearly FVO total, create a matching statement record and a
    # handful of component rows whose sum equals that total.  These are not
    # strictly needed to answer the question but they add more rows and foreign
    # key relationships to the DB.

    def insert_statement_with_components(company_id: int, year: int, total: int):
        # Create statement
        cur.execute(
            "INSERT INTO statements(company_id, year, statement_type) VALUES(?, ?, 'FVO_TOTAL')",
            (company_id, year),
        )
        stmt_id = cur.lastrowid

        # Split total into 4–7 random components
        chunks = random.randint(4, 7)
        remaining = total
        for i in range(1, chunks):
            # Ensure components sum to total
            part = random.randint(-3000, 3000)
            remaining -= part
            cur.execute(
                "INSERT INTO fvo_components(statement_id, line_item, amount) VALUES(?, ?, ?)",
                (stmt_id, f"component_{i}", part),
            )
        # Last component makes the sum exact
        cur.execute(
            "INSERT INTO fvo_components(statement_id, line_item, amount) VALUES(?, ?, ?)",
            (stmt_id, f"component_final", remaining),
        )

    # Add for Goldman Sachs 2017 & 2018 (and some noise years)
    for yr, tot in gs_history:
        insert_statement_with_components(1, yr, tot)

    # Add a few statements for other companies
    for yr, tot in ms_history[:10]:
        insert_statement_with_components(2, yr, tot)
    for yr, tot in citi_history[:10]:
        insert_statement_with_components(3, yr, tot)

    # --------------------- misc transactions (noise) -------------------- #
    random_txns = [
        (random.choice([1, 2, 3]), f"20{random.randint(10, 22)}-0{random.randint(1,9)}-15", random.uniform(-50.0, 50.0))
        for _ in range(500)
    ]
    cur.executemany(
        "INSERT INTO misc_transactions(company_id, txn_date, pnl) VALUES(?, ?, ?)",
        random_txns,
    )

    conn.commit()
    conn.close()


# ------------------------------ CLI entry ------------------------------- #

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
