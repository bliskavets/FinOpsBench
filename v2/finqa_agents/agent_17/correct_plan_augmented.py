import argparse
import os
import sqlite3
import re
from typing import Optional

# Augmented toolset for interacting with the relational schema
import tools_augmented as t  # noqa: E402, import first so we can monkey-patch DB_PATH later

# Synthetic DB generator (augmented version) – used when the DB is absent
import synthetic_db_generator_augmented  # noqa: E402 – imported after tools on purpose

###############################################################################
# Helper utilities                                                            #
###############################################################################

# -------------  Locating / (re-)generating the SQLite database ------------- #

def _table_exists(db_path: str) -> bool:
    """Return *True* if the supplied SQLite file looks like the augmented DB."""
    if not os.path.exists(db_path):
        return False
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        # One of the hallmark tables of the augmented schema is *category_payments*.
        cur.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='category_payments'"
        )
        return cur.fetchone() is not None
    finally:
        conn.close()


def _discover_or_create_db() -> str:
    """Return a usable path to the augmented SQLite DB.

    Search order:
      1. ENV var `SYNTHETIC_DB_PATH` (if valid)
      2. Conventional file `synthetic_finance.db`
      3. First `*.db` in CWD that contains the expected table
      4. Otherwise generate afresh at the conventional path
    """
    cand = os.environ.get("SYNTHETIC_DB_PATH")
    if cand and _table_exists(cand):
        return cand

    default_path = "synthetic_finance.db"
    if _table_exists(default_path):
        return default_path

    for fname in os.listdir():
        if fname.endswith(".db") and _table_exists(fname):
            return fname

    # Could not find a valid DB – create one.
    synthetic_db_generator_augmented.create_db(default_path)
    return default_path


def _ensure_tools_point_to_db() -> None:
    """Make sure `tools_augmented` knows where the DB lives."""
    db_path = _discover_or_create_db()
    t.DB_PATH = db_path  # Monkey-patch so that every tool call sees the file

###############################################################################
# Core reasoning logic                                                        #
###############################################################################

SCENARIO_KEY_PHRASE = "enforceable and legally binding contractual obligations"
CATEGORY_KEYWORDS = ["long-term", "debt", "excl."]  # a subset, case-insensitive
TARGET_PERIOD = "Fiscal 2019"


def _identify_company() -> str:
    """Return the company whose description matches the narrative excerpt."""
    for comp in t.list_companies():
        desc = t.get_company_description(comp).lower()
        if SCENARIO_KEY_PHRASE in desc:
            return comp
    raise RuntimeError("Could not locate the relevant company in the DB.")


def _identify_category(company: str) -> str:
    """Return the exact category name corresponding to the long-term debt row."""
    for cat in t.list_categories(company):
        lowered = cat.lower()
        if all(k in lowered for k in CATEGORY_KEYWORDS):
            return cat
    raise RuntimeError("Failed to find the long-term-debt category for company " + company)


def derive_answer() -> str:
    _ensure_tools_point_to_db()

    company = _identify_company()
    category = _identify_category(company)

    fiscal_2019_amt = t.get_payment_amount(company, category, TARGET_PERIOD)
    total_amt = t.get_total_payments_for_category(company, category)

    percentage = (fiscal_2019_amt / total_amt) * 100.0
    return f"{percentage:.2f}%"

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage (augmented).")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    answer = derive_answer()
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":  # pragma: no cover
    main()