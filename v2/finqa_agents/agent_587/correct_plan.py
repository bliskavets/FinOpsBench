import argparse
from tools import get_utr_balance_dec31, get_utr_liability


def main():
    parser = argparse.ArgumentParser(description="Compute difference between UTR balance and liability for 2015.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    year = 2015

    # 1. Retrieve balance of uncertain tax positions at Dec-31-2015 (in millions)
    balance_dec31 = get_utr_balance_dec31(year)

    # 2. Retrieve liability for uncertain tax positions as of the same date (in millions)
    liability = get_utr_liability(year)

    # 3. Calculate the requested difference
    difference = balance_dec31 - liability  # still in millions

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()