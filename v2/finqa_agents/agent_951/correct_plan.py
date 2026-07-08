import argparse

from tools import get_liability_amount


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # Step-1: pull the required December-31, 2011 balances
    year = 2011
    date_label = "december 31"

    residential_amt = get_liability_amount(year, date_label, "residential mortgages")
    total_amt = get_liability_amount(year, date_label, "total")

    # Step-2: compute the percentage manually to avoid the bug in tools.calculate_percentage
    if total_amt == 0:
        raise ZeroDivisionError("Total liabilities amount is zero – cannot compute percentage.")

    percent_int = int(round(residential_amt / total_amt * 100))
    answer = f"{percent_int}%"

    # Step-3: write the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()