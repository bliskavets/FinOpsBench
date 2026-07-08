import argparse
import math

# Import the public tools that an agent is supposed to use
from tools import (
    get_segment_net_sales,
    get_segment_share_of_consolidated,
    multiply_numbers,
    percentage_change,
)

"""
correct_plan.py
~~~~~~~~~~~~~~~~
This script represents the *gold* reasoning chain that an ideal agent would
follow – exclusively through the public tools – in order to answer the
question:

    "Did consolidated net sales grow from 2007 to 2009 and what was this growth
    in a percentage?"

The real consolidated figures are not stored directly in the database.  They
must be *derived* in two hops:

1. Retrieve the Enterprise Mobility Solutions segment’s net sales for each
   year.
2. Retrieve the fraction that these sales represented of consolidated net
   sales for the same years.
3. Combine those two pieces of information with `multiply_numbers` to obtain a
   proxy for consolidated net sales for each year.
4. Finally, use `percentage_change` to compute the growth and decide whether it
   increased.

The final answer must be formatted exactly in the form:

    "yes , 38.2%"   or   "no , -X.X%"

and written to the path supplied via the `--output` CLI argument.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Years of interest
    yr_old = 2007
    yr_new = 2009

    # Step 1: Obtain segment net sales for both years
    seg_sales_old = get_segment_net_sales(yr_old)  # in millions USD
    seg_sales_new = get_segment_net_sales(yr_new)

    # Step 2: Obtain the segment's share of consolidated net sales
    share_old = get_segment_share_of_consolidated(yr_old)  # fraction
    share_new = get_segment_share_of_consolidated(yr_new)

    # Step 3: Derive proxy consolidated net sales for each year
    cons_old = multiply_numbers(seg_sales_old, share_old)
    cons_new = multiply_numbers(seg_sales_new, share_new)

    # Step 4: Compute percentage growth
    growth_pct = percentage_change(cons_old, cons_new)

    # Step 5: Prepare answer string
    increased = growth_pct > 0
    # One decimal place, using standard rounding rules
    growth_str = f"{round(growth_pct, 1)}%"
    answer = f"{'yes' if increased else 'no'} , {growth_str}"

    # Persist answer for evaluator
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()