import argparse

from tools import get_movement_shares, fetch_vesting_price


def main():
    parser = argparse.ArgumentParser(description="Compute the approximate fair value of the shares vested in 2009 using the provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: retrieve the *absolute* number of shares that vested in 2009
    # ------------------------------------------------------------------
    vested_shares = get_movement_shares(2009, "vested")

    # ------------------------------------------------------------------
    # Step-2: obtain the weighted-average market value per share for 2009
    # ------------------------------------------------------------------
    price_per_share = fetch_vesting_price(2009)

    # ------------------------------------------------------------------
    # Step-3: calculate the approximate fair value of the vested shares
    # ------------------------------------------------------------------
    fair_value = vested_shares * price_per_share

    answer = f"{fair_value:.2f}"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
