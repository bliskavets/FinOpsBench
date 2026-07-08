import argparse
from tools import get_average_price_paid, calculate_percentage_growth


def main():
    parser = argparse.ArgumentParser(description="Compute growth rate in average share price from Oct to Dec 2009.")
    parser.add_argument("--output", required=True, help="Path to file where answer string will be written")
    args = parser.parse_args()

    # Step 1: Retrieve the necessary average prices via the provided tools
    oct_price = get_average_price_paid("october 1-31 2009")
    dec_price = get_average_price_paid("december 1-31 2009")

    if oct_price is None or dec_price is None:
        raise ValueError("Missing price data for October or December 2009 in the database.")

    # Step 2: Calculate percentage growth using the helper tool
    growth_pct = calculate_percentage_growth(oct_price, dec_price, rounding=1)

    # Step 3: Format answer as required (e.g., "30.5%")
    answer_str = f"{growth_pct}%"

    # Step 4: Persist answer to the requested output path
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()