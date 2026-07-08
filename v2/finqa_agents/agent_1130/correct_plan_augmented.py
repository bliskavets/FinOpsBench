import argparse

from tools_augmented import (
    list_companies,
    list_parameters,
    get_company_id,
    get_param_id,
    fetch_param_value,
    calculate_percentage_change,
)


"""
correct_plan_augmented.py
-------------------------
This script reproduces—by *solely* relying on the public helpers from
`tools_augmented.py`—the reasoning chain needed to answer the question:

    "what was the percent of the change in the risk-free rate of return
     from 2008 to 2009?"

Compared with the base environment, the augmented DB scatters information
across multiple tables and introduces distractors.  The explicit steps we
follow (and that therefore an agent must also discover) are:

1. Discover that the company of interest, "Mastercard", exists by scanning
   `list_companies()` and then resolve its surrogate key with
   `get_company_id()`.
2. Obtain the parameter ID for the *exact* string "risk_free_rate" (not the
   misleading "risk_free_rate_estimate") using `get_param_id()`.
3. Pull the numeric values for the years 2008 and 2009 via
   `fetch_param_value()`.
4. Compute the percentage change (2008 → 2009) with
   `calculate_percentage_change()`.
5. Format the result with a trailing percent sign and write it to the path
   provided by `--output`.
"""

YEAR_OLD = 2008
YEAR_NEW = 2009
COMPANY_NAME = "Mastercard"
PARAM_NAME = "risk_free_rate"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve company and parameter surrogate keys.
    # ------------------------------------------------------------------
    if COMPANY_NAME not in list_companies():
        raise RuntimeError(f"Company '{COMPANY_NAME}' not found in database.")

    company_id = get_company_id(COMPANY_NAME)
    if company_id is None:
        raise RuntimeError("Failed to resolve company ID for Mastercard.")

    if PARAM_NAME not in list_parameters():
        raise RuntimeError(f"Parameter '{PARAM_NAME}' absent from database.")

    param_id = get_param_id(PARAM_NAME)
    if param_id is None:
        raise RuntimeError("Failed to resolve parameter ID for risk_free_rate.")

    # ------------------------------------------------------------------
    # 2. Retrieve the two yearly values we need.
    # ------------------------------------------------------------------
    rate_2008 = fetch_param_value(company_id, param_id, YEAR_OLD)
    rate_2009 = fetch_param_value(company_id, param_id, YEAR_NEW)

    if rate_2008 is None or rate_2009 is None:
        raise RuntimeError("Could not fetch risk-free rate for one of the years.")

    # ------------------------------------------------------------------
    # 3. Compute the percentage change (decline from 2008 to 2009).
    # ------------------------------------------------------------------
    percent_change = calculate_percentage_change(rate_2008, rate_2009)

    # ------------------------------------------------------------------
    # 4. Persist answer in the requested format.
    # ------------------------------------------------------------------
    answer = f"{percent_change}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
