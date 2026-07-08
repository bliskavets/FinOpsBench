import argparse
from pathlib import Path

from tools import (
    get_net_sales,
    get_net_earnings,
    calculate_ratio,
    format_percentage,
)

"""
correct_plan.py
----------------
This script reproduces the exact reasoning path an agent is expected to take
(using the public tools only) in order to answer the question:

    "What is the net income margin for 2015?"

Planned tool-usage steps:
1. Fetch net sales for 2015  -> get_net_sales(2015)
2. Fetch net earnings 2015   -> get_net_earnings(2015)
3. Compute the ratio         -> calculate_ratio(earnings, sales)
4. Turn into percentage text -> format_percentage(ratio, decimals=1)

The margin is defined as:   net earnings / net sales.
Each intermediate value is kept explicit to mirror a transparent agent chain
of thought, although they are not strictly required for the final answer.
"""

def main():
    parser = argparse.ArgumentParser(description="Derive the 2015 net income margin using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Step 1: obtain raw figures from the database via tools -----------------
    sales_2015 = get_net_sales(2015)
    earnings_2015 = get_net_earnings(2015)

    # Step 2: compute the net income margin ----------------------------------
    raw_margin = calculate_ratio(earnings_2015, sales_2015)  # e.g. 0.078

    # Step 3: prettify as required by the question ---------------------------
    answer = format_percentage(raw_margin, decimals=1)        # "7.8%"

    # Persist answer ---------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
