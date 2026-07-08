import argparse

from tools import get_goodwill_balance, subtract


def main():
    parser = argparse.ArgumentParser(description="Compute net change in goodwill & intangible assets using tools.")
    parser.add_argument("--output", required=True, help="Path where the computed answer should be written.")
    args = parser.parse_args()

    # Step 1: fetch individual balances (in thousands) for the two fiscal years
    balance_2010 = get_goodwill_balance(2010)
    balance_2011 = get_goodwill_balance(2011)

    # Step 2: calculate the net change between the two balances
    net_change = subtract(balance_2011, balance_2010)

    # Step 3: persist the result exactly as an integer string
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()