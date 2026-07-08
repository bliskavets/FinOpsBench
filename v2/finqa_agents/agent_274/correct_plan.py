import argparse
from typing import List

from tools import list_available_periods, get_cost_for_period


def _compute_total_cost(periods: List[str]) -> int:
    """Helper that sums the cost for all supplied periods (values are *in thousands*)."""
    total = 0
    for period in periods:
        total += get_cost_for_period(period)
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of total contractual costs that occur after 2022 (labelled 'thereafter').")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Discover every period that exists in the cost schedule via the tool
    # ---------------------------------------------------------------------
    periods = list_available_periods()  # e.g. ["2018", "2019", ..., "thereafter"]

    # ---------------------------------------------------------------------
    # 2. Aggregate the total cost across *all* periods (still in thousands)
    # ---------------------------------------------------------------------
    total_cost_thousands = _compute_total_cost(periods)

    # ---------------------------------------------------------------------
    # 3. Isolate the cost scheduled for the time horizon that is strictly
    #    after 2022. In the data this bucket is labelled "thereafter".
    # ---------------------------------------------------------------------
    thereafter_cost_thousands = get_cost_for_period("thereafter")

    # ---------------------------------------------------------------------
    # 4. Compute the requested percentage. We keep everything in the same
    #    unit (thousands) so the ratio is unaffected.
    # ---------------------------------------------------------------------
    percentage = thereafter_cost_thousands / total_cost_thousands * 100

    # We present the answer rounded to two decimal places followed by the
    # percentage symbol, exactly as the question expects.
    answer = f"{percentage:.2f}%"

    # ---------------------------------------------------------------------
    # 5. Persist the answer so that the evaluation harness can read it back
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
