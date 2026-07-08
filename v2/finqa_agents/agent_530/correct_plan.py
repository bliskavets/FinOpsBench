import argparse
from tools import get_grant_fair_value_per_share, calculate_growth_rate


def main():
    parser = argparse.ArgumentParser(description="Derive growth rate in grant-date fair value per share from 2013 to 2014 using tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the two data points needed from the tool layer.
    # ------------------------------------------------------------------
    value_2013 = get_grant_fair_value_per_share(2013)
    value_2014 = get_grant_fair_value_per_share(2014)

    # ------------------------------------------------------------------
    # Step-2: Compute the percentage growth via the dedicated tool.
    # ------------------------------------------------------------------
    growth_rate_str = calculate_growth_rate(value_2013, value_2014, precision=1)

    # ------------------------------------------------------------------
    # Step-3: Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fout:
        fout.write(growth_rate_str)


if __name__ == "__main__":
    main()
