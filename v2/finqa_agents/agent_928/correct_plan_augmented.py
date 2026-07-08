import argparse

from tools_augmented import (
    get_category_id_by_name,
    get_yearly_balance,
    calculate_percentage_change,
    format_percentage,
)


def main() -> str:
    """Compute the percentage change in Devon's level-3 plan assets (2009 → 2010).

    The calculation is performed exclusively through the public tool interface
    provided in tools_augmented.py.  Steps:

    1. Resolve the numeric ID corresponding to the asset category "Level 3".
    2. Retrieve the year-end balances for 2009 and 2010 via the DB-backed tool.
    3. Calculate the percentage change using the helper tool (rounded to one
       decimal place).
    4. Convert the numeric result to a human-readable percentage string.
    """

    # 1. Identify the category
    level3_id = get_category_id_by_name("Level 3")

    # 2. Pull balances for the two target years
    balance_2009 = get_yearly_balance(level3_id, 2009)
    balance_2010 = get_yearly_balance(level3_id, 2010)

    # 3. Compute percentage change (one decimal place by default)
    pct_change = calculate_percentage_change(balance_2009, balance_2010)

    # 4. Format for presentation (e.g., "13.7%")
    answer = format_percentage(pct_change)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage change in Devon's level-3 plan assets (augmented environment)"
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
