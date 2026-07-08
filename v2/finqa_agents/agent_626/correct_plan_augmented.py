import argparse
from tools_augmented import (
    list_periods_between,
    average_commitment,
    format_usd,
)

"""
correct_plan_augmented.py
-------------------------
This script demonstrates—step-by-step—how an *ideal* agent could use the
augmented tool set to answer the question:

    "What is the average value of operating leases during 2010-2014?"

Business interpretation
~~~~~~~~~~~~~~~~~~~~~~~
The SEC disclosure groups lease obligations for the five calendar years
2010-2014 *plus* an aggregated forward bucket labelled "thereafter".  Analysts
normally consider all six figures together when computing an average for the
2010-2014 window.  The augmented synthetic database therefore stores six
operating-lease rows we have to include:
    2010, 2011, 2012, 2013, 2014, thereafter

Plan (mirrors how an agent can do it)
-------------------------------------
1. Discover the list of period labels from 2010 through 2014 (inclusive) by
   calling `list_periods_between()`—this hides the chronological ordering logic.
2. Manually append the special "thereafter" period label to that list.
3. Feed the final list to `average_commitment()` with lease_type="operating"
   to obtain the arithmetic mean.
4. Convert the float to the required single-decimal string via `format_usd()`.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # 1) Period discovery (2010-2014)
    core_periods = list_periods_between("2010", "2014")  # returns ["2010", …, "2014"]

    # 2) Add the forward bucket that belongs to the same disclosure window.
    all_periods = core_periods + ["thereafter"]

    # 3) Compute the arithmetic mean of operating-lease commitments.
    avg_value = average_commitment("operating", all_periods)

    # 4) Format as requested (one decimal place).
    answer = format_usd(avg_value)

    # 5) Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
