import argparse

from tools import (
    get_adjusted_consolidated_cash_flow,
    get_non_tower_cash_flow,
    calculate_percentage,
)


def main():
    """Obtain the required cash-flow figures through the provided tools and
    compute the portion of adjusted consolidated cash flow that comes from
    non-tower cash flow.  The result is written to the --output path.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # Step 1 – fetch the two cash-flow numbers for the relevant period
    adjusted_cf = get_adjusted_consolidated_cash_flow(period_end="2006-12-31", months=12)
    non_tower_cf = get_non_tower_cash_flow(period_end="2006-12-31", months=12)

    # Step 2 – express the non-tower figure as a percentage of the adjusted figure
    answer = calculate_percentage(non_tower_cf, adjusted_cf, decimal_places=1)

    # Step 3 – persist the answer so that the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
