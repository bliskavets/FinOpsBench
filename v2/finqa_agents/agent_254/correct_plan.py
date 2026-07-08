import argparse
from tools import (
    get_metric_value_for_year,
    compute_delta,
)


METRIC_KEY = "cash_cash_equivalents_and_short_term_investments"
TARGET_YEARS = (2007, 2008)  # earlier, later


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1. Fetch the individual metric values for the two years
    value_2007 = get_metric_value_for_year(TARGET_YEARS[0], METRIC_KEY)
    value_2008 = get_metric_value_for_year(TARGET_YEARS[1], METRIC_KEY)

    # 2. Compute the increase (delta)
    increase = compute_delta(value_2008, value_2007)

    # 3. Persist the answer as a plain string (no formatting) so it can be compared verbatim
    with open(args.output, "w") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()