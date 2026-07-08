import argparse
from typing import List

from tools import (
    get_available_years,
    get_notional_amount,
    calculate_ratio,
)


TARGET_YEAR = 2012  # the year relevant for the question


def pick_year(years: List[int]) -> int:
    """Utility that selects the desired fiscal year from the list returned by the DB tool.

    Although we already know the required year from the scenario (2012), we mimic
    an agentic reasoning step by scanning the available years and picking the
    matching one programmatically.
    """
    if TARGET_YEAR not in years:
        raise ValueError(f"Required year {TARGET_YEAR} is not present in DB: {years}")
    return TARGET_YEAR


def main():
    parser = argparse.ArgumentParser(description="Derive ratio of notional amounts.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Step 1: discover which fiscal years are available in the synthetic DB.
    years_available = get_available_years()

    # Step 2: choose the year we care about (2012) from that list.
    year = pick_year(years_available)

    # Step 3: query the two relevant notional amounts (numerator and denominator).
    foreign_hedge_mn = get_notional_amount(year, "foreign_currency_hedge")
    interest_swap_mn = get_notional_amount(year, "interest_rate_swap")

    # Step 4: compute the desired ratio (rounded to 2 decimals) using the helper tool.
    ratio = calculate_ratio(foreign_hedge_mn, interest_swap_mn)

    # Step 5: persist the answer exactly as expected (two-decimal string).
    answer_str = f"{ratio:.2f}"
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()