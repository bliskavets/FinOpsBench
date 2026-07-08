import argparse
from tools_augmented import (
    list_statement_types,
    resolve_category_synonym,
    get_available_years_for_statement,
    get_amount_for_category_year,
    calculate_percentage_change,
)

"""
Correct execution plan (augmented environment)
------------------------------------------------
High-level reasoning used here mirrors what an autonomous agent should do when
faced with the same toolset:
1. Discover which financial statement types exist so we do not hard-code
   knowledge of the schema.  The percent change we care about is a cash-flow
   metric, so we will look for a statement that sounds like it contains cash
   flow information.
2. The narrative often refers to the metric using the synonym
   "operating cash flow" rather than its canonical DB name
   "cash provided by operating activities".  We therefore purposefully start
   with the synonym to demonstrate the use of the resolver tool.
3. Identify two consecutive years (2006 ➜ 2007) for which the metric exists.
   Although we *know* they exist, we still ask the database which years are
   available so that the logic stays general.
4. Pull the two numeric amounts with `get_amount_for_category_year`.
5. Compute the year-over-year percentage change and present it in the expected
   formatting (one decimal place followed by the percent sign).
"""

def main():
    parser = argparse.ArgumentParser(description="Compute answer using augmented tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------
    # 1. Discover statement types and pick the one we need
    # ------------------------------------------------------------
    stmt_types = list_statement_types()
    # Heuristic: choose the one that contains the word "cash" (should be "cashflow")
    cashflow_stmt = None
    for st in stmt_types:
        if "cash" in st.lower():
            cashflow_stmt = st
            break
    if cashflow_stmt is None:
        raise RuntimeError("Could not locate cash-flow statement type in DB.")

    # ------------------------------------------------------------
    # 2. Resolve synonym ➜ canonical category name
    # ------------------------------------------------------------
    alias = "operating cash flow"  # synonym deliberately used
    canonical_category = resolve_category_synonym(alias)

    # ------------------------------------------------------------
    # 3. Determine which years are available for that statement type
    # ------------------------------------------------------------
    years_available = get_available_years_for_statement(cashflow_stmt)
    # We need 2006 and 2007 specifically
    if not (2006 in years_available and 2007 in years_available):
        raise RuntimeError("Required years 2006 and 2007 not present in DB for cash-flow.")

    # ------------------------------------------------------------
    # 4. Retrieve the amounts for 2006 and 2007
    # ------------------------------------------------------------
    amt_2006 = get_amount_for_category_year(canonical_category, 2006, statement_type=cashflow_stmt)
    amt_2007 = get_amount_for_category_year(canonical_category, 2007, statement_type=cashflow_stmt)

    # ------------------------------------------------------------
    # 5. Calculate percentage change
    # ------------------------------------------------------------
    pct_change = calculate_percentage_change(amt_2006, amt_2007)

    answer = f"{pct_change}%"  # format as expected

    # ------------------------------------------------------------
    # 6. Persist answer
    # ------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
