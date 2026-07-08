import argparse

from tools_augmented import (
    list_companies,
    search_metrics_by_keyword,
    get_metric_value,
    calculate_difference,
    format_as_signed_one_decimal,
)

"""
correct_plan_augmented.py
-------------------------
Implements the reference solution for the *augmented* synthetic environment.
The script follows a multi-hop reasoning path that mirrors what we expect a
well-behaved agent to do when faced with the same tool set.

High-level reasoning steps:
  1. Identify the company of interest ("Entergy Corporation"). The script makes
     sure the company actually exists in the DB by consulting `list_companies`.
  2. Discover which metric code corresponds to the debt-to-capital ratio.  We
     purposefully do *not* hard-wire the code ("DEBT_TO_CAPITAL"); instead we
     locate it via a keyword search over metric descriptions using
     `search_metrics_by_keyword`.  This emulates an agent that must first map a
     textual description to an internal code.
  3. Retrieve the debt-to-capital values for 2008 and 2009 for the company via
     `get_metric_value`.
  4. Compute the change in percentage-points (Δ = 2009 − 2008) through
     `calculate_difference`.
  5. Format the result with one decimal place, keeping the minus sign if
     applicable, using `format_as_signed_one_decimal`.
  6. Persist the answer to the file supplied via `--output`.

The expected final answer for the scenario is the string "-2.4".
"""

COMPANY_NAME = "Entergy Corporation"
METRIC_KEYWORD = "debt-to-capital"  # deliberately *not* the exact metric code
YEAR_FROM = 2008
YEAR_TO = 2009


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: sanity-check that the target company is present.
    # ------------------------------------------------------------------
    companies = list_companies()
    if COMPANY_NAME not in companies:
        raise RuntimeError(f"Company '{COMPANY_NAME}' not found in DB. Available: {companies}")

    # ------------------------------------------------------------------
    # Step 2: discover the metric code for debt-to-capital ratio.
    # ------------------------------------------------------------------
    matching_metrics = search_metrics_by_keyword(METRIC_KEYWORD)
    if not matching_metrics:
        raise RuntimeError(f"No metric code matches keyword '{METRIC_KEYWORD}'")
    # If multiple codes were to match, we would need additional disambiguation.
    metric_code = matching_metrics[0]

    # ------------------------------------------------------------------
    # Step 3: fetch the raw metric values for the two years.
    # ------------------------------------------------------------------
    value_2008 = get_metric_value(COMPANY_NAME, metric_code, YEAR_FROM)
    value_2009 = get_metric_value(COMPANY_NAME, metric_code, YEAR_TO)

    # ------------------------------------------------------------------
    # Step 4: compute the change (Δ) in percentage points.
    # ------------------------------------------------------------------
    delta = calculate_difference(value_2008, value_2009)

    # ------------------------------------------------------------------
    # Step 5: pretty-print.
    # ------------------------------------------------------------------
    answer = format_as_signed_one_decimal(delta)

    # ------------------------------------------------------------------
    # Step 6: persist.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
