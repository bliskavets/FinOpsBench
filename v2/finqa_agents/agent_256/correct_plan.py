import argparse
from tools import (
    get_metric_dollar_change,
    get_metric_change_half_percent,
)

METRIC = "capital_gain_distributions_received"
YEAR_FROM = 2007
YEAR_TO = 2008

def compute_percent_change() -> str:
    """Compute the percentage change (as a string like "-33%") for the metric.

    The report stores only half of the absolute percentage change in the
    percent_change_half column.  To get the full percentage change we need to
    multiply that value by two and then apply the algebraic sign that matches
    the *direction* of the dollar change (positive = increase, negative =
    decrease).
    """
    # Step-1: fetch the two pieces of information we need.
    dollar_change = get_metric_dollar_change(METRIC, YEAR_FROM, YEAR_TO)
    half_percent = get_metric_change_half_percent(METRIC, YEAR_FROM, YEAR_TO)

    # Step-2: determine the sign (+1 or ‑1) based on the direction of the
    # dollar change.
    sign = -1 if dollar_change < 0 else 1

    # Step-3: full percentage = sign * 2 * |half_percent|
    full_percent = sign * 2 * half_percent

    # Step-4: format.  The desired answer is an integer percentage with the
    # sign prefix (e.g., "-33%" or "12%"), but if for any reason the number is
    # not a whole integer we keep one decimal.
    if full_percent.is_integer():
        answer = f"{int(full_percent)}%"
    else:
        answer = f"{full_percent:.1f}%"
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_percent_change()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
