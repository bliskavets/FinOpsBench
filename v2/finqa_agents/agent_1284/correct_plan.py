import argparse
from tools import (
    get_beginning_nonvested_outstanding,
    get_vesting_transfer_change,
    calculate_balance_without_grants,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    fiscal_year = 2011

    # Step 1: fetch starting non-vested balance at 1-Jan-2011
    starting_balance = get_beginning_nonvested_outstanding(fiscal_year)

    # Step 2: fetch the change caused by vesting / transfer during the year
    vesting_change = get_vesting_transfer_change(fiscal_year)

    # Step 3: compute the hypothetical year-end balance assuming **no new grants**
    hypothetical_year_end = calculate_balance_without_grants(starting_balance, vesting_change)

    # Produce the answer
    with open(args.output, "w") as f:
        f.write(str(hypothetical_year_end))

if __name__ == "__main__":
    main()