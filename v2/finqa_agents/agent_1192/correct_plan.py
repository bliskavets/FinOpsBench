import argparse

from tools import (
    get_beginning_deferred_sales_balance,
    get_ending_deferred_sales_balance,
)


def compute_net_change(year: int) -> int:
    """Compute the net change in Deferred Sales Inducements balance for a given year.

    Net change = ending balance – beginning balance.
    """
    begin = get_beginning_deferred_sales_balance(year)
    end = get_ending_deferred_sales_balance(year)
    # Both values in our synthetic DB are whole-dollar amounts, so cast to int for clarity.
    return int(end - begin)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan – derive the answer using the exposed tools only."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written."
    )
    args = parser.parse_args()

    # The question asks specifically about 2010
    year_of_interest = 2010
    answer = compute_net_change(year_of_interest)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
