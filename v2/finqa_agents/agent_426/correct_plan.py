import argparse

from tools import (
    get_total_operating_revenue,
    calculate_percentage,
    format_percentage_to_whole_string,
)

"""
correct_plan.py
----------------
This script demonstrates the *exact* chain-of-thought we expect an agent to
follow when the only information source is the tool layer (tools.py).

Logical steps reproduced here:

1. Retrieve Union Pacific's total operating revenues for 2012.
2. Retrieve the same metric for 2013.
3. Compute the ratio 2013 / 2012 in percent using a dedicated helper.
4. Convert the raw percentage into the nearest whole-number string with a "%"
   suffix.

The final answer is then written to the path supplied via --output.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute the increase in total operating revenues in 2013 (percentage relative to 2012)."
    )
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    # --- Step 1 & 2: data acquisition via tools --------------------------------
    revenue_2012 = get_total_operating_revenue(2012)
    revenue_2013 = get_total_operating_revenue(2013)

    # --- Step 3: numerical calculation -----------------------------------------
    raw_pct = calculate_percentage(revenue_2013, revenue_2012)

    # --- Step 4: human-friendly formatting -------------------------------------
    answer = format_percentage_to_whole_string(raw_pct)

    # Persist the answer --------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()