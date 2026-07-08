import argparse
from typing import List

from tools_augmented import (
    list_liquidity_categories,
    get_liquidity_amount_for_year_and_category,
    compute_sum,
    calculate_percent_change,
)


def aggregate_liquidity(year: int) -> float:
    """Return the total liquidity (cash + equivalents + marketable securities)
    for the requested fiscal year using the public tools.
    """
    categories: List[str] = list_liquidity_categories(year)
    amounts: List[float] = [
        get_liquidity_amount_for_year_and_category(year, cat) for cat in categories
    ]
    return compute_sum(amounts)


def main(output_path: str):
    # Step 1 & 2 – obtain total liquidity for 2005 and 2006
    total_2005 = aggregate_liquidity(2005)
    total_2006 = aggregate_liquidity(2006)

    # Step 3 – compute percent change (one decimal place as per the expected answer)
    answer: str = calculate_percent_change(total_2006, total_2005, decimals=1)

    # Step 4 – persist the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percent change in liquidity between FY 2005 and FY 2006 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)