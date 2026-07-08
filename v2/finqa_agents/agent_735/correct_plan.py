import argparse
from typing import List, Dict

from tools import list_all_fiscal_years, get_allowance_activity


def compute_greatest_beginning_allowance_balance() -> int:
    """Use the abstraction tools to determine the greatest beginning allowance
    balance (in millions) across all fiscal years represented in the synthetic
    database.

    The logic follows two hops:
        1. list_all_fiscal_years() – discover which fiscal years are present.
        2. get_allowance_activity(year) – for each year, pull the activity
           figures and check the beginning_balance field.
    """
    fiscal_years: List[str] = list_all_fiscal_years()

    if not fiscal_years:
        raise ValueError("No fiscal years returned from database – cannot proceed.")

    greatest_balance = None

    for year in fiscal_years:
        activity: Dict[str, int] = get_allowance_activity(year)
        if not activity:
            # Skip if the year unexpectedly has no data (robustness safeguard)
            continue
        balance = activity.get("beginning_balance")
        if balance is None:
            continue
        if (greatest_balance is None) or (balance > greatest_balance):
            greatest_balance = balance

    if greatest_balance is None:
        raise ValueError("Could not compute greatest beginning allowance balance – no data found.")

    return greatest_balance


def main():
    parser = argparse.ArgumentParser(
        description="Determine the greatest beginning allowance balance (in millions) using provided tools."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer_int = compute_greatest_beginning_allowance_balance()

    # Write the plain string answer – no extra formatting
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
