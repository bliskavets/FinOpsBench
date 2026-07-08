import argparse
import os
import random
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic *augmented* finance DB generator                                  #
###############################################################################
# The goal of this script is to build a substantially more complex SQLite     #
# schema than the minimal one used in the "basic" environment.  The new       #
# schema maintains the information required to answer the original question   #
# BUT spreads it across several related tables and mixes it with a sizeable   #
# amount of distracting data.  This design forces an agent to perform multi–  #
# hop reasoning (JOINs, filtering by company, account type, year, etc.) to    #
# reach the correct figures.                                                  #
###############################################################################


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------


def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Small convenience wrapper around executemany with commit."""
    cur.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Core DB creation logic
# ---------------------------------------------------------------------------

def create_augmented_finance_db(path: str):
    """Creates a fresh SQLite database with an augmented schema and plenty of
    synthetic (and mostly irrelevant) data.  The information *actually* needed
    to answer the task is still present – but hidden amongst the noise.
    """
    # Ensure idempotency when re-running.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition
    # ---------------------------------------------------------------------

    cur.executescript(
        """
        -- Companies whose balances we track
        CREATE TABLE companies (
            id       INTEGER PRIMARY KEY,
            name     TEXT UNIQUE NOT NULL
        );

        -- Calendar years – stored separately to force an additional JOIN
        CREATE TABLE years (
            id       INTEGER PRIMARY KEY,
            year     INTEGER UNIQUE NOT NULL
        );

        -- Each company can have multiple *accounts* (money-pool, credit facility…)
        CREATE TABLE accounts (
            id           INTEGER PRIMARY KEY,
            company_id   INTEGER NOT NULL,
            account_name TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        -- Actual yearly balances (in thousands) for each (company, account)
        CREATE TABLE balances (
            account_id INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            PRIMARY KEY (account_id, year_id),
            FOREIGN KEY (account_id) REFERENCES accounts(id),
            FOREIGN KEY (year_id)    REFERENCES years(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate reference data – companies & years
    # ---------------------------------------------------------------------

    companies = [
        (1, "Entergy Arkansas"),  # the *relevant* company
        (2, "Entergy Louisiana"),
        (3, "Random Holdings LLC"),
        (4, "Fictitious Power Inc."),
    ]
    _exec_many(cur, "INSERT INTO companies (id, name) VALUES (?, ?);", companies)

    # Create a sequence of years well beyond our window to add noise.
    year_rows = [(i - 2000, i) for i in range(2010, 2023)]  # id = year-2000 just for uniqueness
    _exec_many(cur, "INSERT INTO years (id, year) VALUES (?, ?);", year_rows)

    # Helper maps for convenience
    year_to_id = {year: year - 2000 for year in range(2010, 2023)}

    # ---------------------------------------------------------------------
    # Accounts – every company gets at least a MONEY_POOL account, and most
    # get a few extra irrelevant accounts to muddy the water.
    # ---------------------------------------------------------------------

    account_id_counter = 1
    accounts = []

    def add_account(company_id: int, name: str) -> int:
        nonlocal account_id_counter
        acc_id = account_id_counter
        accounts.append((acc_id, company_id, name))
        account_id_counter += 1
        return acc_id

    # The genuine account we care about.
    entergy_ark_money_pool_acc = add_account(1, "money_pool")

    # Add several red-herring accounts for Entergy Arkansas and other companies.
    random.seed(42)
    extra_account_types = [
        "credit_facility",
        "intercompany_loans",
        "bond_issues",
        "derivative_contracts",
    ]
    for comp_id in range(1, 5):  # iterate over all companies
        for acc_name in extra_account_types:
            add_account(comp_id, acc_name)
    _exec_many(cur, "INSERT INTO accounts (id, company_id, account_name) VALUES (?, ?, ?);", accounts)

    # ---------------------------------------------------------------------
    # Balances – insert the *real* numbers for the money-pool account of
    # Entergy Arkansas, then fill the rest with random junk.
    # ---------------------------------------------------------------------

    balances_rows = []

    # Real data (in thousands).  Negative = payable.
    true_figures = {
        2017: -166_137,
        2016: -51_232,
        2015: -52_742,
        2014:   2_218,  # receivable
    }
    for yr, amt in true_figures.items():
        balances_rows.append((entergy_ark_money_pool_acc, year_to_id[yr], amt))

    # Add lots of irrelevant balances for other accounts / companies / years.
    def random_amount():
        # Generate a realistic looking random amount in thousands (-/+ 250k).
        return random.randint(-250_000, 250_000)

    for acc_id, _comp_id, acc_name in accounts:
        # Skip the rows we have already inserted for the true figures.
        if acc_id == entergy_ark_money_pool_acc and acc_name == "money_pool":
            continue
        for yr in range(2010, 2023):
            # 80% probability of creating a row so that the table is sparse.
            if random.random() < 0.8:
                balances_rows.append((acc_id, year_to_id[yr], random_amount()))

    _exec_many(
        cur,
        "INSERT INTO balances (account_id, year_id, amount_thousands) VALUES (?, ?, ?);",
        balances_rows,
    )

    # Useful indices to speed up queries (and mimic a more realistic schema).
    cur.executescript(
        """
        CREATE INDEX idx_balances_account ON balances(account_id);
        CREATE INDEX idx_balances_year    ON balances(year_id);
        CREATE INDEX idx_accounts_company ON accounts(company_id);
        """
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point – CLI wrapper so that the script can be invoked as requested.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)


if __name__ == "__main__":
    main()
