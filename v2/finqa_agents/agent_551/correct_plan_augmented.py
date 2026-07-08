import argparse

# Import ONLY through the official augmented tool layer — no direct DB access.
from tools_augmented import (
    resolve_company_identifier,
    get_cumulative_value,
    compute_percentage_change,
    format_as_percentage,
)

"""correct_plan_augmented.py
-----------------------------------------------------------------------
Deterministic script that answers the question:
    "What is the ROI of an investment in Teleflex Incorporated from 2013
     to 2014?"

This version relies exclusively on the *augmented* toolset which introduces
an additional indirection (name/alias ➜ company_id ➜ financial data).  The
steps mirror how an ideal agent should proceed but are fully scripted.
-----------------------------------------------------------------------
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Teleflex ROI (2013→2014) using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to output file for the answer text.")
    args = parser.parse_args()

    # -------------------------------------------------------------------
    # STEP 1 – Resolve company identifier via an *alias* (multi-hop path)
    # -------------------------------------------------------------------
    # We intentionally use the simple alias "teleflex" instead of the full
    # canonical name to ensure that alias-resolution logic is exercised.
    company_alias = "teleflex"
    company_id = resolve_company_identifier(company_alias)
    if company_id is None:
        raise RuntimeError(f"Could not resolve company identifier for alias '{company_alias}'.")

    # -------------------------------------------------------------------
    # STEP 2 – Retrieve the cumulative values for 2013 and 2014
    # -------------------------------------------------------------------
    start_year, end_year = 2013, 2014
    start_value = get_cumulative_value(company_id, start_year)
    end_value = get_cumulative_value(company_id, end_year)

    if start_value is None or end_value is None:
        raise RuntimeError("Missing cumulative value(s) required to compute ROI.")

    # -------------------------------------------------------------------
    # STEP 3 – Compute ROI (percentage change)
    # -------------------------------------------------------------------
    roi = compute_percentage_change(start_value, end_value)

    # -------------------------------------------------------------------
    # STEP 4 – Format answer as percentage string (no decimals expected)
    # -------------------------------------------------------------------
    answer = format_as_percentage(roi, decimals=0)

    # -------------------------------------------------------------------
    # STEP 5 – Persist answer
    # -------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()