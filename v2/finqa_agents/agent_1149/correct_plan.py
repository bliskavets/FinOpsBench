import argparse
from decimal import Decimal, ROUND_DOWN

from tools import list_year_end_dates, fetch_total_return


def format_percentage_truncate(value: float, decimals: int = 2) -> str:
    """Format *value* as a percentage string with *decimals* decimal places,
    truncating (not rounding) the extra digits.
    Example: 27.737 -> "27.73%" when *decimals* == 2
    """
    quant = Decimal('1.' + '0' * decimals)  # e.g. Decimal('1.00') for 2 decimals
    truncated = Decimal(str(value)).quantize(quant, rounding=ROUND_DOWN)
    # Normalize to remove possible trailing zeros (keep at least one decimal if needed)
    s = f"{truncated:.{decimals}f}".rstrip('0').rstrip('.')
    return f"{s}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: pull all available year-end dates, sorted chronologically
    dates = list_year_end_dates()  # e.g. ['2012-12-31', '2013-12-31', '2014-12-31', ...]

    # The investment begins at the first date (index 0).
    # "Second year of the investment" refers to the change from the end of year 1 (index 1)
    # to the end of year 2 (index 2).
    first_year_end_date = dates[1]  # 2013-12-31
    second_year_end_date = dates[2]  # 2014-12-31

    # Step 2: fetch total-return index values for the peer group on those two dates
    start_value = fetch_total_return("peer group", first_year_end_date)
    end_value = fetch_total_return("peer group", second_year_end_date)

    # Step 3: compute percentage increase
    pct_increase = (end_value - start_value) / start_value * 100.0

    # Step 4: format the answer exactly as expected (truncate to 2 decimals)
    answer = format_percentage_truncate(pct_increase, 2)

    # Step 5: write the answer to the requested output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()