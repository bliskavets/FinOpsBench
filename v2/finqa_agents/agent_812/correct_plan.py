import argparse

from tools import (
    latest_redemption_amount_billion,
    convert_billion_to_million,
    fund_fair_value_million,
)


def compute_percentage_redeemed() -> str:
    """Return the percentage (as a formatted string, e.g. '48.9%')."""
    # 1. Retrieve most recent hedge-fund redemption (in billions)
    redeemed_bil = latest_redemption_amount_billion("hedge")
    if redeemed_bil is None:
        raise ValueError("No redemption data found for hedge funds.")

    # 2. Convert to millions
    redeemed_mil = convert_billion_to_million(redeemed_bil)

    # 3. Get fair-value of remaining hedge-fund investments at 12/31/2012 (in millions)
    remaining_mil = fund_fair_value_million("hedge", 2012)
    if remaining_mil is None:
        raise ValueError("No fair-value data found for hedge funds at 2012 year-end.")

    # 4. Compute percentage
    percentage = redeemed_mil / remaining_mil * 100

    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = compute_percentage_redeemed()

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()