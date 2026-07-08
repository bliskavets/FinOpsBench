import argparse
from tools_augmented import (
    list_capex_category_codes,
    filter_codes_by_keyword,
    get_capex_value,
    calculate_percentage,
)

"""
correct_plan_augmented.py
-------------------------
Reference (oracle) solution that relies **only** on the public helpers from
`tools_augmented.py`.  The chain of calls mirrors the reasoning path an agent
is expected to discover:

1. Retrieve every CAPEX category code that has a numeric figure for 2015.
2. Among those codes, locate the one whose *description* mentions the word
   "investments" – this is the numerator (part).
3. Locate the code whose description mentions "GAAP" – this is the denominator
   (whole).
4. Fetch the two numeric values.
5. Compute the percentage and format it for downstream evaluation.
"""

# ---------------------------------------------------------------------------
# CORE SOLVER ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def solve(target_year: int = 2015) -> str:
    # 1. What categories do we even have numbers for in *target_year*?
    category_codes = list_capex_category_codes(target_year)
    if not category_codes:
        raise RuntimeError(f"No CAPEX categories with numeric values found for {target_year}.")

    # 2. Identify the *investments* category (numerator).
    invest_codes = filter_codes_by_keyword(category_codes, "investments")
    if not invest_codes:
        raise RuntimeError("Could not locate the investments/affiliates category.")
    invest_code = invest_codes[0]  # There is exactly one such entry in the data.

    # 3. Identify the *GAAP* category (denominator).
    gaap_codes = filter_codes_by_keyword(category_codes, "gaap")
    if not gaap_codes:
        raise RuntimeError("Could not locate the GAAP basis category.")
    gaap_code = gaap_codes[0]

    # 4. Retrieve the numeric values.
    invest_value = get_capex_value(target_year, invest_code)
    gaap_total = get_capex_value(target_year, gaap_code)

    if invest_value is None or gaap_total is None:
        raise RuntimeError("Encountered NULL where a numeric value was expected.")

    # 5. Compute and stringify the percentage.
    pct = calculate_percentage(invest_value, gaap_total, decimals=2)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer string.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
