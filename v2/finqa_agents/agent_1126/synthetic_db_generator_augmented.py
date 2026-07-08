import argparse
import random
import sqlite3
from pathlib import Path
from typing import List

###############################################################
# Augmented synthetic DB generator (fixed version)            #
###############################################################
# The previous attempt failed because the database file might
# already contain a "balance_sheet" table that was created by
# the *minimal* generator (without the `company` column).  When
# we tried to insert into the new column set we got an
# OperationalError.  
#
# The fix:  When building the *augmented* DB we *always* drop
# the old tables (if they exist) before re-creating them with
# the richer schema.
###############################################################

COMPANIES: List[str] = [
    "Snap-on",          # target company – the one our QA refers to
    "ToolMasters Inc.", # decoy
    "EquipPro",         # decoy
]

BALANCE_LINE_ITEMS: List[str] = [
    "cash and cash equivalents",
    "accounts receivable – net",
    "inventories",
    "other current assets",
    "total current assets",
    "accounts payable",
    "notes payable and current maturities of long-term debt",
    "other current liabilities",
    "total current liabilities",
    "total working capital",
]

CURRENCIES = {
    "USD": 1.0,  # anchor currency
    "EUR": 1.12,
    "GBP": 1.30,
}

# Ground-truth amounts (in USD millions) for Snap-on
a_TARGET_LIAB_VALUES = {
    2007: 639.2,
    2006: 682.0,
}

###############################################################################
# SQL DDL strings                                                             #
###############################################################################

CREATE_BALANCE_SHEET_TABLE = """
CREATE TABLE balance_sheet (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    line_item TEXT NOT NULL,
    amount_millions REAL NOT NULL,
    currency TEXT NOT NULL
);
"""

CREATE_EXCHANGE_TABLE = """
CREATE TABLE exchange_rates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    currency TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    rate_to_usd REAL NOT NULL
);
"""

###############################################################################
# Data population helpers                                                     #
###############################################################################

def _insert_exchange_rates(cur: sqlite3.Cursor, years: List[int]):
    """Insert slightly noisy FX rates for each supported currency/year."""
    for year in years:
        for code, base in CURRENCIES.items():
            if code == "USD":
                rate = 1.0
            else:
                rate = round(base * (1 + random.uniform(-0.02, 0.02)), 4)
            cur.execute(
                "INSERT INTO exchange_rates (currency, fiscal_year, rate_to_usd) VALUES (?, ?, ?)",
                (code, year, rate),
            )

def _insert_snap_on_data(cur: sqlite3.Cursor):
    """Insert Snap-on rows – includes the ground-truth liabilities."""
    for year in [2005, 2006, 2007, 2008]:
        for item in BALANCE_LINE_ITEMS:
            if item == "total current liabilities":
                amount = a_TARGET_LIAB_VALUES.get(year, round(random.uniform(500, 750), 1))
            else:
                amount = round(random.uniform(50, 1200), 1)
            cur.execute(
                "INSERT INTO balance_sheet (company, fiscal_year, line_item, amount_millions, currency) "
                "VALUES ('Snap-on', ?, ?, ?, 'USD')",
                (year, item, amount),
            )

def _insert_decoy_company_data(cur: sqlite3.Cursor, company: str):
    """Insert random noisy data for non-target companies (multi-currency)."""
    for year in [2005, 2006, 2007, 2008]:
        for item in BALANCE_LINE_ITEMS:
            amount = round(random.uniform(40, 1500), 1)
            currency = random.choice(list(CURRENCIES.keys()))
            cur.execute(
                "INSERT INTO balance_sheet (company, fiscal_year, line_item, amount_millions, currency) "
                "VALUES (?, ?, ?, ?, ?)",
                (company, year, item, amount, currency),
            )

###############################################################################
# Main routine                                                                #
###############################################################################

def main(output_path: str):
    # Ensure directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Always start from a *fresh* database file to avoid schema mismatch.
    if Path(output_path).exists():
        Path(output_path).unlink()

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Drop tables if they somehow still exist (defensive)
    cur.executescript("DROP TABLE IF EXISTS balance_sheet; DROP TABLE IF EXISTS exchange_rates;")

    # Create fresh schema with the richer column set
    cur.executescript(CREATE_BALANCE_SHEET_TABLE)
    cur.executescript(CREATE_EXCHANGE_TABLE)

    years = [2005, 2006, 2007, 2008]
    _insert_exchange_rates(cur, years)

    # Populate companies: Snap-on (truth + noise) + decoys
    _insert_snap_on_data(cur)
    for co in COMPANIES:
        if co != "Snap-on":
            _insert_decoy_company_data(cur, co)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed version)")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    main(args.output)
