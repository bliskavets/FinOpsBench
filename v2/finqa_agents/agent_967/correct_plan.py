import argparse
from tools import (
    get_theme_parks_revenue,
    get_theme_parks_operating_income,
    calculate_percentage,
)


def main():
    """Derive the operating profit margin for the Theme Parks segment in 2014
    by combining information obtained through the provided tools. The margin
    is defined as operating income before depreciation & amortization divided
    by revenue.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: Retrieve raw figures for 2014 using the abstraction tools
    year = 2014
    revenue_2014 = get_theme_parks_revenue(year)
    operating_income_2014 = get_theme_parks_operating_income(year)

    # Step-2: Convert those numbers into a margin percentage and round to the
    # nearest whole percent, matching the presentation style of the report.
    margin_str = calculate_percentage(operating_income_2014, revenue_2014, round_to_whole=True)

    # Step-3: Persist the answer
    with open(args.output, "w") as f:
        f.write(margin_str)


if __name__ == "__main__":
    main()