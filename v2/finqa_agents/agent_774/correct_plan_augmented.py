import argparse

# Import ONLY the tools we truly need (the rest are distractions)
from tools_augmented import (
    get_beginning_unrecognized_tax_benefit_balance,
    get_ending_unrecognized_tax_benefit_balance,
    get_total_unrecognized_tax_benefit_movements,  # used for an internal consistency check
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the net change in unrecognized tax benefits for fiscal 2007 "
                    "using the *augmented* synthetic database and its tool layer."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer must be written as plain text.",
    )
    args = parser.parse_args()

    ###########################################################################
    # Step 1 – Gather the relevant balances                                  #
    ###########################################################################
    beginning_balance_2007 = get_beginning_unrecognized_tax_benefit_balance(2007)
    ending_balance_2007   = get_ending_unrecognized_tax_benefit_balance(2007)

    ###########################################################################
    # Step 2 – Compute the net change                                         #
    ###########################################################################
    net_change = ending_balance_2007 - beginning_balance_2007

    ###########################################################################
    # Step 3 – (Optional) Sanity-check against the movements aggregation.     #
    #           This is *not* required for the final answer, but a good       #
    #           defensive programming practice that demonstrates a secondary  #
    #           path to the solution.                                         #
    ###########################################################################
    movements_sum = get_total_unrecognized_tax_benefit_movements(2007)
    assert movements_sum == net_change, (
        "Internal check failed: balance delta does not tie to movement totals."
    )

    ###########################################################################
    # Step 4 – Persist the answer                                             #
    ###########################################################################
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(net_change))  # Expected to be the string "3956"


if __name__ == "__main__":
    main()
