import argparse
import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# 1) Import PUBLIC tools (agent will have access to the same API)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories_with_unrecognized_balance,
    list_award_codes_by_category,
    describe_award_code,
    get_unrecognized_compensation,
)

# ---------------------------------------------------------------------------
# 2)  Import the AUGMENTED DB generator so we can ensure that the expected
#     schema/data exist before we start querying via the tool-layer.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
#  Helper: make sure the augmented database (with the `unrecognized_compensation`
#          table) is present.  If it is missing, or if a *minimal* version of
#          the DB is present, we (re)generate it in-place so that subsequent
#          tool calls succeed.
# ---------------------------------------------------------------------------

def _ensure_augmented_db():
    """Create the augmented DB if it does not yet contain the expected table."""
    needs_regen = False

    if not os.path.exists(DB_PATH):
        needs_regen = True
    else:
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute("SELECT 1 FROM sqlite_master WHERE name='unrecognized_compensation' AND type='table';")
                if cur.fetchone() is None:
                    # The DB *exists* but lacks the augmented schema.
                    needs_regen = True
        except sqlite3.Error:
            # Corrupt DB – simply recreate.
            needs_regen = True

    if needs_regen:
        create_augmented_database(DB_PATH)

# ---------------------------------------------------------------------------
#  Core computation (relies SOLELY on public tool APIs)
# ---------------------------------------------------------------------------

def _pick_code_by_keyword(codes: List[str], keyword: str) -> str:
    """Return the first award code/description that matches *keyword*."""
    kw = keyword.lower()
    for code in codes:
        if kw in code.lower():
            return code
        if kw in describe_award_code(code).lower():
            return code
    raise ValueError(f"Keyword '{keyword}' not found in any award code: {codes}")


def compute_ratio(as_of_date: str = "2011-12-31") -> str:
    """Compute (RSRS 2011) / (RPSRS converted) using the public tools."""

    # 0️⃣  Safeguard: the DB must be the *augmented* one.
    _ensure_augmented_db()

    # 1️⃣  Discover which award *categories* carry balances for the date.
    categories = list_categories_with_unrecognized_balance(as_of_date)
    if not {"RSRS", "RPSRS"}.issubset(categories):
        raise RuntimeError("Required categories not present in DB for given date.")

    # 2️⃣  Within each category locate the precise AWARD CODES we care about.
    rsrs_code  = _pick_code_by_keyword(list_award_codes_by_category("RSRS"),  "2011")
    rpsrs_code = _pick_code_by_keyword(list_award_codes_by_category("RPSRS"), "conv")

    # 3️⃣  Fetch unrecognised compensation amounts.
    rsrs_amt  = get_unrecognized_compensation(as_of_date, rsrs_code)
    rpsrs_amt = get_unrecognized_compensation(as_of_date, rpsrs_code)
    if rsrs_amt is None or rpsrs_amt is None:
        raise RuntimeError("Could not retrieve necessary compensation amounts.")

    # 4️⃣  Compute and format ratio.
    ratio = rsrs_amt / rpsrs_amt
    return f"{ratio:.1f}"

# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute RSRS/RPSRS ratio in augmented environment")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(answer)


if __name__ == "__main__":
    main()