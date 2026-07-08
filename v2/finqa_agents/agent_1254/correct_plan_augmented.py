import argparse
import math

from tools_augmented import (
    list_assumptions_in_category,
    get_assumption_id,
    get_fiscal_year_id,
    get_assumption_value,
    compute_percentage_change,
    floor_to_two_decimals,
)

"""
correct_plan_augmented.py
-------------------------
Reference implementation that solves the question *via* the augmented
relational schema + tool layer.

The chain-of-thought deliberately walks through several hops so that it mirrors
how an agent is expected to reason when only the higher-level tools are
available (no direct SQL):

1. Discover the relevant assumption name – we probe the "option_pricing"
   category to make sure that "expected_volatility" is indeed listed there.
2. Convert the human-readable fiscal years (2012, 2013) into their internal
   primary-key IDs with `get_fiscal_year_id`.
3. Convert the assumption name into its internal ID using `get_assumption_id`.
4. Fetch the raw numeric values for each (year_id, assumption_id) pair.
5. Compute the percentage change using the dedicated helper.
6. Truncate (floor) the result to two decimal places – this replicates the
   presentation convention observed in the disclosure (3.95 % instead of
   3.96 %).
7. Persist the final answer into the file supplied via `--output`.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Verify / discover the assumption resides in the right cat.
    # --------------------------------------------------------------
    option_pricing_assumptions = list_assumptions_in_category("option_pricing")
    if "expected_volatility" not in option_pricing_assumptions:
        raise RuntimeError("Database invariant violated – 'expected_volatility' not present.")

    # --------------------------------------------------------------
    # 2. Map fiscal years → internal IDs (multi-hop ①)
    # --------------------------------------------------------------
    year_2012_id = get_fiscal_year_id(2012)
    year_2013_id = get_fiscal_year_id(2013)

    # --------------------------------------------------------------
    # 3. Map assumption name → internal ID (multi-hop ②)
    # --------------------------------------------------------------
    exp_vol_assump_id = get_assumption_id("expected_volatility")

    # --------------------------------------------------------------
    # 4. Retrieve the numeric disclosures (multi-hop ③)
    # --------------------------------------------------------------
    vol_2012 = get_assumption_value(year_2012_id, exp_vol_assump_id)
    vol_2013 = get_assumption_value(year_2013_id, exp_vol_assump_id)

    # --------------------------------------------------------------
    # 5. Compute % change year-over-year
    # --------------------------------------------------------------
    pct_change_raw = compute_percentage_change(vol_2012, vol_2013)

    # --------------------------------------------------------------
    # 6. Presentation: floor to two decimals & format
    # --------------------------------------------------------------
    pct_change_trunc = floor_to_two_decimals(pct_change_raw)
    answer_str = f"{pct_change_trunc:.2f}%"  # e.g. "3.95%"

    # --------------------------------------------------------------
    # 7. Output for the evaluation harness
    # --------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
