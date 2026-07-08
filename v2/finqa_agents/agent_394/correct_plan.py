import argparse

from tools import (
    get_number_of_shares_purchased,
    get_weighted_average_share_price,
    dollars_to_millions,
)


def compute_cash_received_in_millions(target_year: int) -> float:
    """Return the total cash employees paid to purchase shares through the ESPP
    in **millions of U.S. dollars** for the specified year.
    The calculation follows the logical steps an analyst would perform:
    1. Retrieve the number of shares bought in the year.
    2. Retrieve the weighted-average price those employees paid per share.
    3. Multiply to obtain the aggregate cash in dollars.
    4. Convert the result to millions of dollars for reporting consistency.
    """
    shares = get_number_of_shares_purchased(target_year)
    price_per_share = get_weighted_average_share_price(target_year)

    total_cash_dollars = shares * price_per_share  # step 3
    total_cash_millions = dollars_to_millions(total_cash_dollars)  # step 4
    return total_cash_millions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the final answer should be stored.",
    )
    args = parser.parse_args()

    # The question specifically asks for the 2009 amount.
    result = compute_cash_received_in_millions(2009)

    # The authoritative answer is stated with one decimal place precision.
    answer_str = f"{result:.1f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()