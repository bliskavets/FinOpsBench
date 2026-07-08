import argparse
from tools_augmented import (
    find_department_codes_by_keyword,
    find_category_codes_by_keyword,
    get_expense_amount,
    calculate_percentage_change,
    format_percentage,
)

"""correct_plan_augmented.py
--------------------------------------------------------------------
Gold (oracle) implementation for the *augmented* environment.
It showcases a multi-hop reasoning chain that an LLM agent is
expected to reconstruct with the help of the provided tools.

Logical steps
=============
1. Identify which department code stands for Research & Development
   – use *find_department_codes_by_keyword('research')*.   (hop-1)
2. Identify which expense category code corresponds to research costs
   – use *find_category_codes_by_keyword('research')*.       (hop-2)
3. Fetch the 2015 and 2016 amounts for that (dept, category) pair
   – use *get_expense_amount()* twice.                      (hop-3 & 4)
4. Compute the percentage change from 2015 → 2016            (hop-5)
5. Nicely format it with one decimal place.                  (hop-6)
6. Persist to the filepath passed via --output.

The deliberate use of the *keyword* based discovery helpers forces the
solution to be non-trivial (the agent cannot hard-code "RD" / "RESEARCH"
without first finding them).
"""

def _discover_rd_department() -> str:
    """Return the department code whose name contains 'research'.
    Raises if no unique match is found so that the calling logic is
    forced to be precise (mirrors what an LLM needs to do).
    """
    codes = find_department_codes_by_keyword("research")
    if len(codes) == 0:
        raise RuntimeError("No department containing 'research' found.")
    if len(codes) > 1:
        raise RuntimeError(
            f"Ambiguous department match for keyword 'research': {codes}"
        )
    return codes[0]

def _discover_research_category() -> str:
    codes = find_category_codes_by_keyword("research")
    if len(codes) == 0:
        raise RuntimeError("No expense category containing 'research' found.")
    if len(codes) > 1:
        raise RuntimeError(
            f"Ambiguous category match for keyword 'research': {codes}"
        )
    return codes[0]

def main():
    parser = argparse.ArgumentParser(
        description="Oracle solver for percentage change in R&D expense 2015→2016 (augmented env)."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1 & 2. Discover the required codes through keyword search
    # --------------------------------------------------------------
    rd_dept_code = _discover_rd_department()      # should resolve to "RD"
    research_cat_code = _discover_research_category()  # should resolve to "RESEARCH"

    # --------------------------------------------------------------
    # 3. Retrieve the raw numbers for 2015 and 2016
    # --------------------------------------------------------------
    amount_2015 = get_expense_amount(2015, rd_dept_code, research_cat_code)
    amount_2016 = get_expense_amount(2016, rd_dept_code, research_cat_code)

    # --------------------------------------------------------------
    # 4. Compute percentage change
    # --------------------------------------------------------------
    pct_change = calculate_percentage_change(amount_2015, amount_2016)

    # --------------------------------------------------------------
    # 5. Pretty format (one decimal place)
    # --------------------------------------------------------------
    answer_str = format_percentage(pct_change, decimals=1)

    # --------------------------------------------------------------
    # 6. Persist
    # --------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()