import argparse

# Import the augmented tool-kit
from tools_augmented import (
    get_ending_unrecognized_tax_benefit,
    get_category_id,
    get_rollforward_amount_by_id,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2015 ending balance of unrecognised tax benefits excluding settlements (augmented DB)."
    )
    parser.add_argument(
        "--output", required=True, help="Destination file that will contain the computed answer"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Obtain the DEC-31 ending balance *as reported* (already
    #         includes the settlements reduction).
    # ------------------------------------------------------------------
    ending_with_settlements = get_ending_unrecognized_tax_benefit(2015)  # → 364

    # ------------------------------------------------------------------
    # Step-2: Fetch the settlements line-item for 2015.  In the augmented
    #         schema this requires two hops:   name → id  → amount.
    # ------------------------------------------------------------------
    settlements_cat_id = get_category_id("settlements")
    settlement_impact = get_rollforward_amount_by_id(2015, settlements_cat_id)  # → −17

    # ------------------------------------------------------------------
    # Step-3: Reverse the settlements impact to see what the ending balance
    #         *would have been* if there had been no settlements.
    #         The reported balance ALREADY reflects the negative amount, so
    #         we add it back (i.e. subtract the negative number).
    # ------------------------------------------------------------------
    ending_without_settlements = ending_with_settlements - settlement_impact  # 364 − (−17) = 381

    answer = str(int(ending_without_settlements))  # "381"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
