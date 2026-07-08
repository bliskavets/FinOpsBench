import argparse

from tools import (
    get_restricted_stock_compensation,
    compute_percentage_of_amount,
    format_million_amount,
)


PERCENTAGE_TO_USE = 20  # 20 % of the compensation will be allocated
TARGET_YEAR = 2008


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Fetch compensation expense for restricted stock for 2008
    compensation_2008_million = get_restricted_stock_compensation(TARGET_YEAR)

    # 2. Compute 20 % of that amount
    twenty_percent_million = compute_percentage_of_amount(compensation_2008_million, PERCENTAGE_TO_USE)

    # 3. Format as human-readable answer
    answer_str = format_million_amount(twenty_percent_million, precision=2)

    # 4. Persist answer
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(answer_str)


if __name__ == "__main__":
    main()