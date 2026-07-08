import argparse

from tools import (
    get_cash_provided_by_operating_activities,
    get_free_cash_flow,
    compute_absolute_decline,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: Gather raw figures for the year in question (2013) using dedicated tools
    year = 2013
    cash_ops = get_cash_provided_by_operating_activities(year)
    free_cf = get_free_cash_flow(year)

    # Step-2: Calculate the absolute decline between the two figures
    decline_abs = compute_absolute_decline(cash_ops, free_cf)

    # Step-3: Convert the absolute decline into a percentage of the operating cash
    decline_pct = compute_percentage(decline_abs, cash_ops, precision=1)

    # Step-4: Persist the answer in the required output file
    with open(args.output, "w") as f:
        f.write(decline_pct)


if __name__ == "__main__":
    main()