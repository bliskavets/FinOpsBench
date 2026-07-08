import argparse

from tools_augmented import (
    get_movement_type_id,
    get_absolute_amount_for_movement,
    compute_percentage_change,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent increase in valuation allowance reductions between 2016 and 2018 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # Step 1: resolve the internal ID of the movement type "reductions".
    # (This is not strictly required for the final math, but demonstrates an
    # extra hop that an agent might take.)
    reductions_type_id = get_movement_type_id("reductions")
    # We do not actually need `reductions_type_id` for subsequent high-level
    # helpers, but obtaining it here illustrates the deeper relational
    # structure of the DB and forces an additional reasoning step.

    # Step 2: fetch absolute amounts for 2016 and 2018 using the public helper.
    base_year = 2016
    comparison_year = 2018
    reductions_2016 = get_absolute_amount_for_movement(base_year, "reductions")
    reductions_2018 = get_absolute_amount_for_movement(comparison_year, "reductions")

    # Step 3: compute the percentage change.
    percent_change = compute_percentage_change(reductions_2016, reductions_2018)

    # Step 4: format the result to one decimal place followed by a percent sign.
    answer = f"{percent_change:.1f}%"

    # Write the answer to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
