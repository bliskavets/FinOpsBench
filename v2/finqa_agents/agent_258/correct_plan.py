import argparse

from tools import get_cash_dividends_amount, get_common_stock_repurchases_amount


def calculate_total_cash_returned(year: int) -> int:
    """Return total cash returned to shareholders for the given year.

    Total cash returned is defined as:  |Dividends paid| + |Common-stock
    repurchases|.  Values retrieved from the tools are negative (cash outflow).
    The function converts them to absolute values before summing.
    """
    dividends = get_cash_dividends_amount(year)          # e.g. -497.0
    repurchases = get_common_stock_repurchases_amount(year)  # e.g. -227.0

    total_returned = abs(dividends) + abs(repurchases)
    return int(total_returned)  # business convention is to show as whole millions


def main():
    parser = argparse.ArgumentParser(
        description="Compute total cash returned to shareholders and write answer to file"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = calculate_total_cash_returned(2012)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()