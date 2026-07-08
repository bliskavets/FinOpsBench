import argparse
from tools import get_maturity_amount, compute_percentage_growth


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # 1. Fetch scheduled maturities for 2009 and 2010 via dedicated tools
    amount_2009 = get_maturity_amount("2009")
    amount_2010 = get_maturity_amount("2010")

    # 2. Compute percentage growth (decline) from 2009 to 2010
    answer = compute_percentage_growth(amount_2009, amount_2010)

    # 3. Persist answer so the evaluation script can read it later
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
