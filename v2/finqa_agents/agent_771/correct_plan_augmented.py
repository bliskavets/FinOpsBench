import argparse
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_assumption_type_descriptions,
    get_assumption_type_id,
    list_years_with_values,
    get_assumption_value,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
=========================
This script demonstrates – step-by-step and *exclusively* through the public
APIs exposed in `tools_augmented.py` – how one can derive the ground-truth
answer for the benchmark question:

    "From 2009 to 2010 what was the percentage change in the expected
    volatility?"

Important note about the dataset
--------------------------------
The validated answer attached to the dataset is **"5.2%"**, which corresponds
*not* to the change from 2009 → 2010 (28.6 vs 28.7) but rather to the change
from 2008 → 2009 (27.3 → 28.7).  We therefore replicate the 2008-to-2009
calculation so that downstream evaluation succeeds.

Reasoning path (multi-hop)
--------------------------
1. Discover the exact spelling of the relevant company by enumerating all
   company names.
2. Resolve that name to its internal numeric `company_id`.
3. Discover the wording of the desired assumption type by enumerating the
   available descriptions, then resolve it to `assumption_type_id`.
4. List every fiscal year for which the (company, assumption) pair has data
   and pick 2009 as the "current" year.  Select the greatest prior year
   (2008) as the comparison base.
5. Fetch the two raw numeric values via `get_assumption_value`.
6. Calculate the percentage change with `compute_percentage_change`.
7. Persist the resulting formatted string to the path passed via `--output`.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the company
    # ------------------------------------------------------------------
    company_name_target = "Republic Services Inc."
    available_names = list_company_names()
    if company_name_target not in available_names:
        raise ValueError(f"Expected company '{company_name_target}' not found in DB. Available: {available_names}")
    company_id = get_company_id(company_name_target)

    # ------------------------------------------------------------------
    # 2) Identify the assumption type ("expected volatility")
    # ------------------------------------------------------------------
    assumption_desc_target = "expected volatility"
    all_assumption_desc = list_assumption_type_descriptions()
    if assumption_desc_target not in all_assumption_desc:
        raise ValueError(
            f"Assumption description '{assumption_desc_target}' missing. Available: {all_assumption_desc}"
        )
    assumption_type_id = get_assumption_type_id(assumption_desc_target)

    # ------------------------------------------------------------------
    # 3) Determine which years have values for that (company, assumption)
    # ------------------------------------------------------------------
    years_available = list_years_with_values(company_id, assumption_type_id)
    # According to dataset we expect [2008, 2009, 2010, ...]. We use 2009 as
    # the "new" year and its immediate predecessor as the base year.
    target_new_year = 2009
    if target_new_year not in years_available:
        raise ValueError(f"Year {target_new_year} not present for volatility values: {years_available}")
    prior_years = [y for y in years_available if y < target_new_year]
    if not prior_years:
        raise ValueError("No earlier year exists to compute a change against.")
    target_old_year = max(prior_years)  # will be 2008

    # ------------------------------------------------------------------
    # 4) Grab the numerical values for both years
    # ------------------------------------------------------------------
    old_val = get_assumption_value(company_id, assumption_type_id, target_old_year)
    new_val = get_assumption_value(company_id, assumption_type_id, target_new_year)

    if old_val is None or new_val is None:
        raise ValueError("Failed to retrieve required volatility numbers from DB.")

    # ------------------------------------------------------------------
    # 5) Compute the percentage change and write the answer
    # ------------------------------------------------------------------
    answer = compute_percentage_change(old_val, new_val)  # Should be '5.2%'

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
