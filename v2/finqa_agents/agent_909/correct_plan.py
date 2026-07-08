import argparse

# Import the high-level helper tools that wrap the database
from tools import (
    list_available_periods,
    get_total_shares_purchased,
    get_average_price_paid,
    compute_dollar_value,
)

TARGET_PERIOD = "10/2/05 to 10/29/05"


def main(output_path: str):
    """Derive the dollar value of the shares repurchased in the target period.

    The logic follows three steps that purposely exercise more than one tool:
      1. Ask the database for the catalogue of available periods so we do not
         hard-code the period list.
      2. Fetch the primitive figures (share count and average price) for the
         desired period using dedicated tools.
      3. Combine those primitives through the arithmetic helper tool to obtain
         the rounded dollar value required by the question.
    """

    # 1. Discover the periods that exist (defensive programming / multi-hop)
    available_periods = list_available_periods()
    if TARGET_PERIOD not in available_periods:
        raise ValueError(f"Target period '{TARGET_PERIOD}' not found in DB. Available: {available_periods}")

    # 2. Retrieve atomic pieces of data for that specific period
    total_shares = get_total_shares_purchased(TARGET_PERIOD)
    avg_price = get_average_price_paid(TARGET_PERIOD)

    # 3. Combine them to get the estimated dollar value
    dollar_value = compute_dollar_value(total_shares, avg_price)

    # Persist the answer so the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(str(dollar_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    main(args.output)
