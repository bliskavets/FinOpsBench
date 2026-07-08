import argparse

from tools_augmented import (
    get_acquisition_id,
    get_line_item_amount,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# Correct plan (augmented DB):                                               
#   1. Obtain the acquisition id for the Synopsys → Magma deal.             
#   2. Pull the goodwill amount (numerator) for that acquisition.           
#   3. Pull the total purchase allocation amount (denominator).             
#   4. Compute goodwill as a % of total purchase allocation.                
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute goodwill percentage of total purchase allocation using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: locate the correct acquisition (case-insensitive match)
    acq_id = get_acquisition_id("Synopsys, Inc.", "Magma Design Automation, Inc.")

    # Step 2: fetch required line-item figures (in thousands of dollars)
    goodwill_amt = get_line_item_amount(acq_id, "goodwill")
    total_allocation_amt = get_line_item_amount(acq_id, "total_purchase_allocation")

    # Step 3: compute percentage (rounded to nearest whole %)
    answer_str = calculate_percentage(goodwill_amt, total_allocation_amt, round_to_int=True)

    # Step 4: persist
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
