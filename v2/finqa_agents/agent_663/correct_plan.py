import argparse
from tools import get_stock_compensation_amount

"""
correct_plan.py
----------------
This script represents the reference (oracle) solution for the environment’s
question:
    "What was the change in the stock-compensation-plans RSU in millions from
     2007 to 2008?"

The script relies **only** on the public tools defined in tools.py.  It does
not access the database directly.  It performs the following steps:

1. Retrieve the RSU amount for 2007 via the helper tool.
2. Retrieve the RSU amount for 2008 via the helper tool.
3. Compute the difference (2008 – 2007) in millions of USD.
4. Write the numeric answer as a string to the path supplied via --output.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Step 1 & 2: obtain RSU amounts for the two years
    rsu_2007 = get_stock_compensation_amount("rsus", 2007)
    rsu_2008 = get_stock_compensation_amount("rsus", 2008)

    # Step 3: compute the change
    change_millions = rsu_2008 - rsu_2007  # positive means an increase

    # Step 4: persist answer
    with open(args.output, "w") as f:
        f.write(str(change_millions))


if __name__ == "__main__":
    main()
