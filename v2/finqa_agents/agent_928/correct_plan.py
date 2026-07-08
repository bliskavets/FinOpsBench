import argparse

from tools import (
    get_level3_asset_balance,
    calculate_percentage_change,
    format_percentage,
)


def main() -> str:
    """Derive the required answer strictly through the available tools.

    Steps:
    1. Fetch year-end balances for 2009 and 2010 via the database-backed tool.
    2. Compute the percent change using the provided helper.
    3. Convert to a human-readable percentage string.
    """

    balance_2009 = get_level3_asset_balance(2009)
    balance_2010 = get_level3_asset_balance(2010)

    pct_change = calculate_percentage_change(balance_2009, balance_2010)
    answer = format_percentage(pct_change)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage change in Devon's level-3 plan assets from 2009 to 2010 via tools"
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
