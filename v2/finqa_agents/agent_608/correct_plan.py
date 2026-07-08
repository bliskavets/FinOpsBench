import argparse
from tools import (
    list_available_periods,
    get_average_share_price,
    get_max_authorized_purchase_value,
    calculate_possible_share_count,
)


def derive_answer() -> int:
    """Core logic following the same multi-hop reasoning an agent should perform.

    1. Discover which periods exist (simulating an exploration step).
    2. Select the target period that matches the question.
    3. Fetch the two numerical inputs needed for the computation
       – the remaining authorised dollar value and the average execution price.
    4. Compute the approximate number of shares that can be purchased with that value.
    """
    # Step 1: enumerate periods (not strictly required for the maths but demonstrates
    # how an agent would first explore what data is present).
    periods = list_available_periods()

    target_period = "10/2/05 to 10/29/05"
    if target_period not in periods:
        raise RuntimeError(f"Target period '{target_period}' not found in database.")

    # Step 2: fetch required numeric values
    avg_price = get_average_share_price(target_period)
    max_value = get_max_authorized_purchase_value(target_period)

    # Step 3: perform calculation
    possible_shares = calculate_possible_share_count(max_value, avg_price)
    return possible_shares


def main():
    parser = argparse.ArgumentParser(description="Correct plan that uses high-level tools to solve the share-repurchase task.")
    parser.add_argument("--output", required=True, help="Where to write the final answer (text file).")
    args = parser.parse_args()

    answer_int = derive_answer()

    # The evaluation harness expects the answer to be returned as a plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
