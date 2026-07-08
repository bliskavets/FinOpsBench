import argparse
import math

from tools import get_expected_volatility_for_year

"""
correct_plan.py
---------------
This script illustrates the *reference* chain-of-thought an agent is expected
to discover.  Instead of hard-coding the numeric disclosures, we retrieve them
through the domain tools that sit on top of the synthetic database.

Steps followed:
1. Use `get_expected_volatility_for_year` to pull the 2012 and 2013 values.
2. Compute the percentage change from 2012 → 2013.
3. Truncate (floor) the result to two decimal places, mirroring the presentation
   convention found in the source document (yields 3.95% instead of 3.96%).
4. Write the formatted answer (e.g. "3.95%") to the file supplied via
   `--output`.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the output file to write the answer"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Retrieve the raw assumptions for both years via the tools layer.
    # ---------------------------------------------------------------------
    vol_2012 = get_expected_volatility_for_year(2012)  # 27.8
    vol_2013 = get_expected_volatility_for_year(2013)  # 28.9

    # ---------------------------------------------------------------------
    # 2. Compute the year-over-year percentage change.
    #    formula: ((new - old) / old) * 100
    # ---------------------------------------------------------------------
    pct_change = ((vol_2013 - vol_2012) / vol_2012) * 100  # → ≈ 3.957553...

    # ---------------------------------------------------------------------
    # 3. Truncate to 2 decimal places (flooring behaviour).
    # ---------------------------------------------------------------------
    pct_change_trunc = math.floor(pct_change * 100) / 100  # → 3.95

    answer = f"{pct_change_trunc:.2f}%"  # "3.95%"

    # ---------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness.
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
