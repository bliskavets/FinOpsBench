import argparse
from typing import List

# Import augmented toolbox
from tools_augmented import (
    list_years_for_category,
    get_rollforward_value_dollars,
    average,
)

###############################################################################
# Helper logic                                                                #
###############################################################################

def dollars_to_thousands(amount_dollars: int) -> int:
    """Utility converter (kept here rather than tools_augmented on purpose)."""
    return round(amount_dollars / 1_000)


def compute_avg_beginning_balance_thousands(years: List[int]) -> int:
    """For each year provided, pull the beginning-balance *dollar* amount from the
    DB, convert it to **thousands**, then return the arithmetic mean rounded to
    the nearest whole integer (still expressed in thousands)."""

    balances_thousands = []
    for yr in years:
        dollars = get_rollforward_value_dollars(yr, "beginning_balance")  # hop 1: DB lookup
        thousands = dollars_to_thousands(dollars)                          # hop 2: unit convert
        balances_thousands.append(thousands)

    return int(round(average(balances_thousands)))                         # hop 3: aggregate


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average beginning balance (in thousands) for 2017, 2016, 2015 using augmented tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ----------------------------------------------------------------------
    # 1) Discover which fiscal years have a beginning-balance entry at all.
    # ----------------------------------------------------------------------
    available_years = list_years_for_category("beginning_balance")  # list in DESC order

    # ----------------------------------------------------------------------
    # 2) Filter down to the exact years the business question cares about.
    # ----------------------------------------------------------------------
    desired_years_set = {2017, 2016, 2015}
    target_years = [yr for yr in available_years if yr in desired_years_set]

    if len(target_years) != 3:
        raise ValueError("One or more of the required years (2017, 2016, 2015) is missing from the DB.")

    # ----------------------------------------------------------------------
    # 3) Compute the required average (still in *thousands* as per reference).
    # ----------------------------------------------------------------------
    answer_thousands = compute_avg_beginning_balance_thousands(target_years)

    # ----------------------------------------------------------------------
    # 4) Persist the answer for the test harness.
    # ----------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer_thousands))


if __name__ == "__main__":
    main()
