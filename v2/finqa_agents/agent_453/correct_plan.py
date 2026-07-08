import argparse
from tools import get_dividend_amount, calculate_percentage_growth

def main(output_path: str):
    """Obtain 2010 and 2011 dividend figures via the tools layer, compute the
    percentage growth with a helper tool, and persist the formatted answer."""

    # 1. Retrieve the required raw numbers (in million USD)
    dividend_2010 = get_dividend_amount(2010)
    dividend_2011 = get_dividend_amount(2011)

    # 2. Calculate the percentage growth between the two years
    growth_pct = calculate_percentage_growth(dividend_2010, dividend_2011)

    # 3. Format exactly as expected (one decimal place + percent sign)
    answer = f"{growth_pct}%"

    # 4. Persist to the requested output file
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    main(args.output)
