import argparse
from tools import (
    get_gaap_capital_expenditures,
    calculate_percentage_decrease,
)


def main():
    # 1. Retrieve GAAP capital expenditures for 2015 and 2016 via the provided tools
    val_2015 = get_gaap_capital_expenditures(2015)
    val_2016 = get_gaap_capital_expenditures(2016)

    # 2. Compute the percentage decrease going from 2015 to 2016
    pct_decrease = calculate_percentage_decrease(val_2015, val_2016)

    # 3. Format the answer exactly as required (two-decimal percentage string)
    answer = f"{pct_decrease:.2f}%"

    # 4. Write answer to the requested output file path
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
