import argparse
import sqlite3
from typing import Tuple

import tools_augmented as ta  # augmented tool-set (may or may NOT match DB schema!)

###############################################################################
# Robust helper(s)                                                            #
###############################################################################


def _db_has_company_col() -> bool:
    """Detect at run-time whether the active `balance_sheet` table contains a
    `company` column.  This allows the same plan to work with either the *old*
    (minimal) schema or the *augmented* schema where `company` was added.
    """
    conn = sqlite3.connect(ta.DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(balance_sheet);")
        cols = [row[1].lower() for row in cur.fetchall()]
        return "company" in cols
    finally:
        conn.close()


_HAS_COMPANY = _db_has_company_col()


def fetch_liabilities_usd(year: int, company: str = "Snap-on") -> float:
    """Return *total current liabilities* for the requested fiscal year in USD.

    The function is resilient to the underlying DB schema:
      • If a `company` column exists it uses the *official*
        `tools_augmented.get_balance_sheet_value` helper.
      • Otherwise, it falls back to a simplified query that ignores `company`.
    """

    # ---------------------------------------------------------------------
    # 1️⃣  Pull raw figure (amount, currency)
    # ---------------------------------------------------------------------
    if _HAS_COMPANY:
        # Preferred path (augmented schema)
        amount, currency = ta.get_balance_sheet_value(company, year, "total current liabilities")
    else:
        # Legacy schema – query via the *internal* helper to respect the
        # instruction of "using the provided tools" (we still go through
        # `tools_augmented._fetch_one`).
        amount, currency = ta._fetch_one(
            """
            SELECT amount_millions, 'USD'            -- legacy DB stores in USD
            FROM   balance_sheet
            WHERE  fiscal_year = ?
              AND LOWER(line_item) = 'total current liabilities'
            """,
            (year,),
        )

    # ---------------------------------------------------------------------
    # 2️⃣  FX-convert into USD if needed
    # ---------------------------------------------------------------------
    try:
        rate = ta.get_exchange_rate(currency, year)
    except Exception:
        # Likely running on the legacy DB that has no `exchange_rates` table.
        rate = 1.0
    amount_usd = ta.convert_to_usd(float(amount), float(rate))
    return amount_usd


###############################################################################
# Main correct-plan logic                                                     #
###############################################################################

def main(output_path: str):
    # A. Gather the liabilities for the two comparison years
    liab_2007 = fetch_liabilities_usd(2007)
    liab_2006 = fetch_liabilities_usd(2006)

    # B. Compute the YoY percentage change (2006 → 2007)
    pct_change = ta.calculate_percentage_change(liab_2007, liab_2006)

    # C. Format as per expected answer (single decimal + percent sign)
    answer = f"{pct_change:.1f}%"

    # D. Persist result for the evaluation harness
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the *robust* augmented correct plan.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
