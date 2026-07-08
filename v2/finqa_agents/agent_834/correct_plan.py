import argparse

from tools import (
    get_recurring_leasing_costs,
    get_total_recurring_capital_expenditures,
)


def calculate_leasing_share(year: int) -> str:
    """Return the share (in percent) of recurring leasing costs in total
    recurring capital expenditures for the specified year, formatted as a
    percentage string with one decimal place (e.g. "37.5%").
    """
    leasing_amount = get_recurring_leasing_costs(year)
    total_amount = get_total_recurring_capital_expenditures(year)

    if total_amount == 0:
        raise ZeroDivisionError("Total recurring capital expenditures is zero – cannot compute share.")

    percent = round(leasing_amount / total_amount * 100, 1)
    return f"{percent}%"


def main(output_path: str, year: int = 2007):
    answer = calculate_leasing_share(year)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the leasing-cost share for a given fiscal year.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    parser.add_argument("--year", type=int, default=2007, help="Fiscal year to analyse (default: 2007)")
    args = parser.parse_args()

    main(args.output, args.year)
