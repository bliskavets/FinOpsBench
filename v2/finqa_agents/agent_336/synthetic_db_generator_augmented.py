import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version builds a noticeably more complex finance database than
`synthetic_db_generator.py` so that an agent must perform several hops – and
avoid a few red-herrings – to obtain the figures required for the calculation
of **working-capital turnover for 2015**.

Key design decisions for extra complexity
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
1.  Introduce a *companies* dimension so that multiple entities share the same
    tables (our target company has `company_id = 1`).  Dummy companies create
    distracting rows.
2.  Split balance-sheet information into *current assets* and *current
    liabilities*; the agent must compute *working capital* as their difference
    instead of reading it directly.
3.  Add additional, irrelevant accounts (e.g., “goodwill”, “long-term debt”)
    as noise.
4.  Store income-statement data in the traditional **wide** format while
    balance-sheet data go into a **long** format (account name → value).  This
    forces the agent to pick the right table and filter for the correct
    account.
5.  Insert extra fiscal years (2010-2020) for every company – only 2014 and
    2015 are needed, but the surplus rows complicate naïve retrieval logic.
"""

TARGET_COMPANY_ID = 1  # the company we care about
OTHER_COMPANY_COUNT = 3  # synthetic peers
FISCAL_YEARS = list(range(2010, 2021))  # 2010-2020 inclusive

# ---------------------------------------------------------------------------
#   Table-creation helpers
# ---------------------------------------------------------------------------

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # Drop existing tables for idempotency.
    cur.executescript(
        """
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS income_statement;
        DROP TABLE IF EXISTS balance_sheet_accounts;
        """
    )

    # Companies master table
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT NOT NULL
        )
        """
    )

    # Wide-format income statement
    cur.execute(
        """
        CREATE TABLE income_statement (
            company_id       INTEGER,
            year             INTEGER,
            revenue          INTEGER,  -- millions USD
            operating_income INTEGER,
            operating_margin REAL,     -- percent
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )

    # Long-format balance sheet: one row per account
    cur.execute(
        """
        CREATE TABLE balance_sheet_accounts (
            company_id   INTEGER,
            year         INTEGER,
            account      TEXT,   -- e.g., 'current_assets'
            value        INTEGER,  -- millions USD
            PRIMARY KEY (company_id, year, account),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )

    con.commit()

# ---------------------------------------------------------------------------
#   Data population helpers
# ---------------------------------------------------------------------------

def insert_companies(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert the target company
    cur.execute("INSERT INTO companies(company_id, name) VALUES (?, ?)", (TARGET_COMPANY_ID, "Target PLC"))

    # Insert a few distractor companies
    for cid in range(2, OTHER_COMPANY_COUNT + 2):
        cur.execute("INSERT INTO companies(company_id, name) VALUES (?, ?)", (cid, f"DummyCo {cid}"))

    con.commit()


def insert_income_statement(con: sqlite3.Connection):
    """Populate revenue etc.  Only correct numbers for Target PLC in 2013-2015; everything
    else is random noise."""
    cur = con.cursor()

    # Correct rows for the *target* company
    true_rows = [
        (TARGET_COMPANY_ID, 2013, 7789, 1540, 19.8),
        (TARGET_COMPANY_ID, 2014, 7834, 1648, 21.0),
        (TARGET_COMPANY_ID, 2015, 7426, 1506, 20.3),
    ]
    cur.executemany(
        "INSERT INTO income_statement(company_id, year, revenue, operating_income, operating_margin) VALUES (?,?,?,?,?)",
        true_rows,
    )

    # Add extra (irrelevant) fiscal years for the target company with plausible synthetic data
    for year in FISCAL_YEARS:
        if year in {2013, 2014, 2015}:
            continue  # already inserted
        revenue = random.randint(6000, 9000)
        op_income = int(revenue * random.uniform(0.15, 0.25))
        op_margin = round(100 * op_income / revenue, 1)
        cur.execute(
            "INSERT INTO income_statement(company_id, year, revenue, operating_income, operating_margin) VALUES (?,?,?,?,?)",
            (TARGET_COMPANY_ID, year, revenue, op_income, op_margin),
        )

    # Insert random data for *other* companies across all years
    for cid in range(2, OTHER_COMPANY_COUNT + 2):
        for year in FISCAL_YEARS:
            revenue = random.randint(4000, 12000)
            op_income = int(revenue * random.uniform(0.05, 0.3))
            op_margin = round(100 * op_income / revenue, 1)
            cur.execute(
                "INSERT INTO income_statement(company_id, year, revenue, operating_income, operating_margin) VALUES (?,?,?,?,?)",
                (cid, year, revenue, op_income, op_margin),
            )

    con.commit()


def insert_balance_sheet(con: sqlite3.Connection):
    cur = con.cursor()

    # True current-asset / current-liability figures for target company 2014-2015
    # so that working capital (CA − CL) equals 809 (2014) and 886 (2015)
    true_ca_cl = {
        2014: (2500, 1691),  # CA, CL  → 809
        2015: (2700, 1814),  # CA, CL  → 886
    }

    # Insert correct rows for required accounts plus some noise accounts
    noise_accounts = ["goodwill", "long_term_debt", "intangible_assets"]

    for year, (ca, cl) in true_ca_cl.items():
        cur.execute(
            "INSERT INTO balance_sheet_accounts(company_id, year, account, value) VALUES (?,?,?,?)",
            (TARGET_COMPANY_ID, year, "current_assets", ca),
        )
        cur.execute(
            "INSERT INTO balance_sheet_accounts(company_id, year, account, value) VALUES (?,?,?,?)",
            (TARGET_COMPANY_ID, year, "current_liabilities", cl),
        )
        # add noise accounts for the same year
        for acct in noise_accounts:
            cur.execute(
                "INSERT INTO balance_sheet_accounts(company_id, year, account, value) VALUES (?,?,?,?)",
                (TARGET_COMPANY_ID, year, acct, random.randint(100, 2000)),
            )

    # Fill *all* other years for the target company with random numbers
    for year in FISCAL_YEARS:
        if year in true_ca_cl:
            continue
        cur.execute(
            "INSERT INTO balance_sheet_accounts(company_id, year, account, value) VALUES (?,?,?,?)",
            (TARGET_COMPANY_ID, year, "current_assets", random.randint(1500, 3500)),
        )
        cur.execute(
            "INSERT INTO balance_sheet_accounts(company_id, year, account, value) VALUES (?,?,?,?)",
            (TARGET_COMPANY_ID, year, "current_liabilities", random.randint(800, 3000)),
        )

    # Populate all accounts for *other* companies (purely distractors)
    for cid in range(2, OTHER_COMPANY_COUNT + 2):
        for year in FISCAL_YEARS:
            ca = random.randint(1000, 4000)
            cl = random.randint(700, 3500)
            cur.executemany(
                "INSERT INTO balance_sheet_accounts(company_id, year, account, value) VALUES (?,?,?,?)",
                [
                    (cid, year, "current_assets", ca),
                    (cid, year, "current_liabilities", cl),
                ],
            )

    con.commit()

# ---------------------------------------------------------------------------
#   Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Use `detect_types=sqlite3.PARSE_DECLTYPES` so reading back integers remains int.
    con = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
    try:
        create_schema(con)
        insert_companies(con)
        insert_income_statement(con)
        insert_balance_sheet(con)
        print(f"Augmented synthetic finance DB written to {db_path}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
