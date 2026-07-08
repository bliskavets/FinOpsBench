import argparse
from tools import (
    list_available_translation_adjustment_years,
    get_translation_adjustment_balance,
    divide_and_round,
)


def compute_ratio_2005_to_2004() -> str:
    """Compute the ratio of the 2005 balance to the 2004 balance.

    The calculation intentionally performs more than one logical step so that
    the reasoning path is explicit and test-able:

    1. Discover which years are present in the database.
    2. Fetch the balances for 2005 and 2004 (validate that both years exist).
    3. Compute the ratio using the helper that rounds to a single decimal place.
    4. Convert the result to string for downstream comparison / evaluation.
    """
    available_years = list_available_translation_adjustment_years()
    if 2004 not in available_years or 2005 not in available_years:
        raise ValueError("Required years (2004 & 2005) are not present in the database.")

    balance_2005 = get_translation_adjustment_balance(2005)
    balance_2004 = get_translation_adjustment_balance(2004)

    ratio = divide_and_round(balance_2005, balance_2004, decimals=1)
    return str(ratio)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested ratio and write it to a file.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_ratio_2005_to_2004()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
