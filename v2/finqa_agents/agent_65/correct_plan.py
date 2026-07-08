import argparse

from tools import (
    get_net_interest_income_managed,
    get_cib_markets_net_interest_income,
    calculate_share_as_percent,
)


def compute_answer(year: int = 2016) -> str:
    """Derive the required percentage for a given year using the available tools."""

    # Step-1: pull raw figures from the database through abstraction tools
    total_managed_nii = get_net_interest_income_managed(year)
    cib_nii = get_cib_markets_net_interest_income(year)

    # Step-2: convert to percentage string with one decimal place
    percentage_str = calculate_share_as_percent(cib_nii, total_managed_nii, decimals=1)
    return percentage_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
