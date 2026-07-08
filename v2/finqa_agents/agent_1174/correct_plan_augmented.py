import argparse
from pathlib import Path

from tools_augmented import (
    list_liability_categories,
    list_liability_years,
    get_liability_amount,
    compute_percentage_decrease,
)


def solve() -> str:
    """Follow a multi-hop path through the augmented toolset to derive the answer.

    1. Enumerate all liability categories stored in the DB.
    2. Pick the category whose name contains the key phrase
       "Deferred Compensation", which unambiguously designates the required
       category ("Deferred Compensation and Benefit Liability").
    3. Discover the list of years for which liability data exists for that
       category.
    4. Retrieve the 2017 and 2018 liability amounts.
    5. Compute the percentage decrease from 2017 ➜ 2018 formatted to two
       decimal places followed by the percent sign (e.g., "7.97%").
    """

    # 1. Discover categories
    categories = list_liability_categories()

    # 2. Identify the relevant category (robust to minor wording changes)
    try:
        target_category = next(c for c in categories if "Deferred Compensation" in c)
    except StopIteration:
        raise ValueError(
            "Could not locate the 'Deferred Compensation and Benefit Liability' category in the database."
        )

    # 3. List available years (mainly to demonstrate another hop)
    years = list_liability_years(target_category)
    if 2017 not in years or 2018 not in years:
        raise ValueError("Required years 2017 and 2018 not found for liability amounts.")

    # 4. Fetch amounts for the two years of interest
    amt_2017 = get_liability_amount(target_category, 2017)
    amt_2018 = get_liability_amount(target_category, 2018)

    # 5. Compute percentage decrease
    answer = compute_percentage_decrease(previous_value=amt_2017, current_value=amt_2018, decimals=2)

    return answer


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer using augmented tools.")
    parser.add_argument("--output", required=True, type=Path, help="File path where the answer will be written.")
    args = parser.parse_args()

    result = solve()

    # Ensure output directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
