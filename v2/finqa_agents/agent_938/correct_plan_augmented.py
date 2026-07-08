import argparse
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

# ---------------------------------------------------------------------------
# Before importing the tool layer we make *sure* that the underlying SQLite
# file conforms to the *augmented* schema (i.e., contains `company_id`, etc.).
# If the file is missing or still in the *basic* form, we transparently
# rebuild it by invoking `synthetic_db_generator_augmented.py`.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _database_is_augmented(db_path: str = DB_PATH) -> bool:
    """Return True iff the *capitalized_costs* table contains `company_id`."""
    if not Path(db_path).exists():
        return False
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(capitalized_costs);")
        cols = {row[1] for row in cur.fetchall()}  # second field = column name
        return "company_id" in cols and "currency_id" in cols
    except sqlite3.Error:
        return False
    finally:
        try:
            conn.close()
        except Exception:  # pragma: no cover – extreme edge-case
            pass


def _ensure_augmented_db():
    """Rebuild the SQLite database *only* if it is missing or stale."""
    if _database_is_augmented():
        return  # ✅ everything is fine

    # Lazy import to avoid circular dependency when the DB is already correct
    from synthetic_db_generator_augmented import main as rebuild_db

    # Recreate DB at the standard location
    rebuild_db(DB_PATH)


# Ensure the database is ready *before* the first tool import
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# Import ONLY the public tools exposed by the *augmented* toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_categories_for_company,
    get_category_id,
    get_fiscal_year_id,
    get_capitalized_cost,
)

########################################
# Internal helper functions (no tools) #
########################################

def _pick_target_company(keyword: str = "eog") -> str:
    """Return the unique company whose name includes the specified *keyword*."""
    kw = keyword.lower()
    for comp in list_all_companies():  # 1st hop
        if kw in comp.lower():
            return comp
    raise RuntimeError("Target company not found in the dataset.")


def _pick_target_category(company_id: int, required=("net", "capitalized", "cost")) -> str:
    """Return the category for *company_id* that contains all *required* words."""
    req = [w.lower() for w in required]
    for cat in list_categories_for_company(company_id):  # 2nd hop
        low = cat.lower()
        if all(w in low for w in req):
            return cat
    raise RuntimeError("Target cost category not found for the given company.")


def _pct_increase(new: int, old: int) -> str:
    pct = (Decimal(new) - Decimal(old)) / Decimal(old) * Decimal(100)
    pct_str = pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{pct_str}%"

################
# MAIN ROUTINE #
################

def main(output_path: str):
    # 1) Resolve the company
    company_name = _pick_target_company()
    company_id = get_company_id(company_name)  # 3rd hop
    if company_id is None:
        raise RuntimeError("Unexpected: company id lookup failed.")

    # 2) Resolve the relevant category for that company
    category_name = _pick_target_category(company_id)
    category_id = get_category_id(category_name)  # 4th hop
    if category_id is None:
        raise RuntimeError("Unexpected: category id lookup failed.")

    # 3) Resolve fiscal-year surrogate keys
    fy2017_id = get_fiscal_year_id(2017)  # 5th hop
    fy2018_id = get_fiscal_year_id(2018)
    if fy2017_id is None or fy2018_id is None:
        raise RuntimeError("Fiscal-year dimension incomplete (needs 2017 & 2018).")

    # 4) Retrieve the amounts in USD (two tool calls – 6th & 7th hops)
    val_2017 = get_capitalized_cost(company_id, category_id, fy2017_id, "USD")
    val_2018 = get_capitalized_cost(company_id, category_id, fy2018_id, "USD")
    if val_2017 is None or val_2018 is None:
        raise RuntimeError("Required capitalized-cost figures missing.")

    # 5) Compute answer
    answer = _pct_increase(val_2018, val_2017)

    # 6) Save
    Path(output_path).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute % increase in net capitalized costs (augmented DB).")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(args.output)