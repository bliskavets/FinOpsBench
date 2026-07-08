import argparse

from tools import (
    get_operating_cash_flow_millions,
    calculate_percentage_change,
    format_percentage_rounded,
)

def main():
    parser = argparse.ArgumentParser(description="Follow the correct plan to compute the percentage increase in net cash provided by operating activities for 2013 versus 2012.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1. Retrieve the required operating cash-flow figures (in millions) for both years.
    cash_flow_2013 = get_operating_cash_flow_millions(2013)
    cash_flow_2012 = get_operating_cash_flow_millions(2012)

    # 2. Compute the percentage change from 2012 to 2013.
    pct_change = calculate_percentage_change(cash_flow_2013, cash_flow_2012)

    # 3. Round and format the percentage as an integer with a percent sign.
    answer = format_percentage_rounded(pct_change)

    # 4. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)

    # Also return the answer for convenience when the script is imported and called programmatically.
    return answer


if __name__ == "__main__":
    main()