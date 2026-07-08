import argparse
from tools import fetch_incentive_share_balance, compute_balance_difference


def main():
    parser = argparse.ArgumentParser(description="Compute change in non-vested incentive/performance unit share balance using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the computed answer.")
    args = parser.parse_args()

    # Step 1: obtain the year-end balances for both years
    balance_2013 = fetch_incentive_share_balance(2013)
    balance_2014 = fetch_incentive_share_balance(2014)

    # Step 2: compute the change (2014 – 2013)
    change = compute_balance_difference(2013, 2014)

    # Small sanity check: ensure manual subtraction matches helper result
    assert change == balance_2014 - balance_2013, "Mismatch in computed change values."

    # Step 3: persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
