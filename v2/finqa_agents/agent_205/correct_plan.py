import argparse
from typing import List

# Import tool functions from tools.py
from tools import (
    get_periods_with_vested_awards,
    get_total_fair_value,
    calculate_percentage_change,
)


TARGET_NEW_PERIOD = "2017"  # the "newer" period (numerator in pct change)
TARGET_OLD_PERIOD = "2016_transition"  # the "older" period (denominator)


def select_relevant_periods(periods: List[str]):
    """Return True if both target periods are present in *periods*, else raise.
    This extra helper is not strictly necessary for the arithmetic but demonstrates
    a small piece of reasoning an agent will have to perform: making sure the
    database indeed contains the fiscal periods it intends to compare.
    """
    missing = [p for p in (TARGET_NEW_PERIOD, TARGET_OLD_PERIOD) if p not in periods]
    if missing:
        raise ValueError(f"Required period label(s) missing from DB: {', '.join(missing)}")



def main():
    parser = argparse.ArgumentParser(
        description="Compute % change in total fair value of vested awards from 2016 to 2017 via tools"
    )
    parser.add_argument("--output", required=True, help="Where to store the final answer")
    args = parser.parse_args()

    # 1. Discover what fiscal periods are available (first hop)
    available_periods = get_periods_with_vested_awards()
    select_relevant_periods(available_periods)  # sanity-check

    # 2. Fetch the monetary figures for each relevant period (second & third hops)
    value_2017 = get_total_fair_value(TARGET_NEW_PERIOD)
    value_2016 = get_total_fair_value(TARGET_OLD_PERIOD)

    # 3. Compute the percentage change (final hop)
    answer = calculate_percentage_change(value_2017, value_2016)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()