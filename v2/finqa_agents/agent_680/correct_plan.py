import argparse
from tools import (
    get_third_party_sales,
    get_end_market_share,
    calculate_value_of_percentage,
)

"""
correct_plan.py
----------------
Deterministic (non-agentic) implementation of the reasoning chain that
answers the question:
    "What is the total of dollars brought in by the aerospace end market
     segment in 2015?"

It relies exclusively on the high-level helper functions exposed in
`tools.py`.  The expected multi-hop path is:
    1. get_third_party_sales -> obtain total segment sales for 2015
    2. get_end_market_share  -> obtain the % coming from the aerospace market
    3. calculate_value_of_percentage -> convert percentage to absolute value
The result is rounded to one decimal place, matching the published answer
format (3739.4).
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using provided domain tools"
    )
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: fetch the raw numbers
    # ------------------------------------------------------------------
    segment = "engineered products and solutions"
    year = 2015
    market = "aerospace"

    total_sales_2015 = get_third_party_sales(segment, year)
    aero_share_percent = get_end_market_share(segment, market)

    # ------------------------------------------------------------------
    # Step 2: compute the absolute aerospace sales figure
    # ------------------------------------------------------------------
    aero_sales_2015 = calculate_value_of_percentage(total_sales_2015, aero_share_percent)

    # Round to one decimal place as in the gold answer
    answer = round(aero_sales_2015, 1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
