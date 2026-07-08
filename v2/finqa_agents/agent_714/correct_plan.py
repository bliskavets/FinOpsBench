import argparse
from tools import (
    get_cash_beginning_of_period,
    get_cash_end_of_period,
    calculate_percentage_change,
)

def main():
    """Derive the percentual decrease in cash & cash equivalents for 2004.

    The logic follows these concrete steps (and thereby mirrors how an agent
    might chain tools):
        1. Fetch the beginning-of-period cash balance via the dedicated tool.
        2. Fetch the end-of-period cash balance via its matching tool.
        3. Feed both numbers into the percentage-change tool to compute the
           drop relative to the starting balance.
        4. Format the number to two decimals followed by the percent sign.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    fiscal_year = 2004

    # Step 1 & 2: obtain raw balances
    start_balance = get_cash_beginning_of_period(fiscal_year)
    end_balance = get_cash_end_of_period(fiscal_year)

    # Step 3: compute the percentual decrease (positive value for a drop)
    percentage_drop = calculate_percentage_change(start_balance, end_balance)

    # Step 4: format as a percentage string with two decimal places
    answer = f"{percentage_drop:.2f}%"

    # Persist result
    with open(args.output, "w") as out_file:
        out_file.write(answer)


if __name__ == "__main__":
    main()
