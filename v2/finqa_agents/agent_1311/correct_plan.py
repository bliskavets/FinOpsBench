import argparse
from tools import get_depreciation_increase

"""
correct_plan.py
================
Computes the total percentage that depreciation "was up" across the two
consecutive year-over-year comparisons mentioned in the business narrative:
  • 2014 vs 2013  →  7 %
  • 2013 vs 2012  →  1 %
The script retrieves each individual percentage via the abstracted helper
functions defined in tools.py and sums them to obtain the final answer (8 %).
The result is written to the path provided via the mandatory --output CLI
argument.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1 – obtain individual year-over-year percentages using the tools.
    increase_2014_vs_2013 = get_depreciation_increase(2014, 2013)
    increase_2013_vs_2012 = get_depreciation_increase(2013, 2012)

    # Step 2 – add the two figures to get the combined increase.
    total_increase = increase_2014_vs_2013 + increase_2013_vs_2012

    answer = f"{total_increase}%"  # format as string with percent symbol

    # Step 3 – persist the answer so the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()