import argparse

from tools_augmented import (
    get_beginning_nonvested_units,
    get_net_units_for_event_type,
    compute_year_end_without_grants,
)

def main():
    """Follow the multi-hop reasoning chain to obtain the required answer.

    Question restated:  For performance share units, *without the grants during
    the year*, what would be the balance in shares outstanding at
    31-Dec-2011 (non-vested)?

    Logical steps:
      1. Fetch the non-vested balance that existed at the BEGINNING of FY-2011.
      2. Determine the net change caused by VESTING/transfer events during the
         same fiscal year (this is a negative number).
      3. Combine the two numbers to derive a hypothetical year-end balance that
         excludes the impact of any new GRANT events.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    fiscal_year = 2011

    # Step-1: beginning balance (non-vested)
    beginning_units = get_beginning_nonvested_units(fiscal_year)

    # Step-2: net units that left the pool because they vested / were transferred
    vesting_change = get_net_units_for_event_type(fiscal_year, "VESTING")

    # Step-3: compute the hypothetical year-end balance *excluding* grants
    hypothetical_ending_balance = compute_year_end_without_grants(
        beginning_units, vesting_change
    )

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as fh:
        fh.write(str(hypothetical_ending_balance))

if __name__ == "__main__":
    main()
