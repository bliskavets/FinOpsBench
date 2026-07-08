import argparse

from tools import get_risk_free_rate, calculate_percentage_change


# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script reproduces – using ONLY the exposed tools – the reasoning steps
# that lead to the answer for the question:
#   "what was the percent of the change in the risk-free rate of return from
#    2008 to 2009?"
#
# Steps executed below (and therefore expected from an agent):
#   1. Fetch the risk-free rate for 2008 with `get_risk_free_rate`.
#   2. Fetch the risk-free rate for 2009 with `get_risk_free_rate`.
#   3. Feed both numbers into `calculate_percentage_change` to obtain the
#      percentage decline.
#   4. Format the result with a trailing % sign and write it to the requested
#      output file.
# ---------------------------------------------------------------------------


YEAR_OLD = 2008
YEAR_NEW = 2009


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # 1. Pull the two relevant data points using the data-access tools.
    rate_2008 = get_risk_free_rate(YEAR_OLD)
    rate_2009 = get_risk_free_rate(YEAR_NEW)

    if rate_2008 is None or rate_2009 is None:
        raise RuntimeError("Could not retrieve the required risk-free rates from DB.")

    # 2. Compute the percentage change (2008 ➜ 2009).
    percent_change = calculate_percentage_change(rate_2008, rate_2009)

    # 3. Produce the final answer string.
    answer = f"{percent_change}%"

    # 4. Persist the answer for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()