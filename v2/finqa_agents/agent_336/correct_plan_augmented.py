import argparse
from pathlib import Path

from tools_augmented import (
    list_company_names,
    get_company_id,
    get_current_assets,
    get_current_liabilities,
    subtract,
    average,
    get_revenue,
    ratio,
    round_to_one_decimal,
)

"""
correct_plan_augmented.py
-------------------------
A deterministic, non-agentic reference implementation that solves the task

    "What is the working-capital turnover in 2015?"

against the *augmented* synthetic database as produced by
``synthetic_db_generator_augmented.py`` and queried through the helper tools in
``tools_augmented.py``.

The chain-of-thought mirrors the multi-hop reasoning an LLM is expected to
follow:

1. Discover the target company ID from its human-readable name.
2. Fetch current-asset and current-liability balances for 2014 and 2015.
3. Compute working capital for each year (CA − CL).
4. Calculate the average working capital that underpins the 2015 turnover.
5. Retrieve the 2015 revenue figure.
6. Derive the raw turnover ratio (Revenue ÷ Average WC).
7. Round the result to a single decimal place.

The script writes the answer as a plain string to the path supplied via
``--output`` so that the evaluation harness can ingest it directly.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the company we care about
    # ------------------------------------------------------------------
    # (Listing all names first is not strictly necessary, but it demonstrates
    #  how an agent could discover the available entities.)
    company_names = list_company_names()
    if "Target PLC" not in company_names:
        raise RuntimeError("Target PLC expected in the database but was not found.")

    company_id = get_company_id("Target PLC")

    # ------------------------------------------------------------------
    # 2. Pull the raw balance-sheet components for 2014 and 2015
    # ------------------------------------------------------------------
    ca_2014 = get_current_assets(company_id, 2014)
    cl_2014 = get_current_liabilities(company_id, 2014)
    ca_2015 = get_current_assets(company_id, 2015)
    cl_2015 = get_current_liabilities(company_id, 2015)

    # ------------------------------------------------------------------
    # 3. Compute the working-capital figures per year (CA − CL)
    # ------------------------------------------------------------------
    wc_2014 = subtract(ca_2014, cl_2014)
    wc_2015 = subtract(ca_2015, cl_2015)

    # ------------------------------------------------------------------
    # 4. Average working capital for the 2015 turnover calculation
    # ------------------------------------------------------------------
    avg_wc = average([wc_2014, wc_2015])

    # ------------------------------------------------------------------
    # 5. Fetch 2015 revenue
    # ------------------------------------------------------------------
    revenue_2015 = get_revenue(company_id, 2015)

    # ------------------------------------------------------------------
    # 6. Compute the raw turnover ratio
    # ------------------------------------------------------------------
    turnover_raw = ratio(revenue_2015, avg_wc)

    # ------------------------------------------------------------------
    # 7. Round to one decimal place, per disclosure convention
    # ------------------------------------------------------------------
    turnover_rounded = round_to_one_decimal(turnover_raw)

    # ------------------------------------------------------------------
    # 8. Persist the answer for the test harness
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(turnover_rounded))


if __name__ == "__main__":
    main()
