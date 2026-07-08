import argparse

from tools_augmented import (
    find_allowance_type,
    get_allowance_amount_by_type_id,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# correct_plan_augmented.py – Uses the *augmented* tool-set to answer:
#   "What was 2018 allowance for borrowed funds used during construction as a
#    percentage of allowance for other funds used during construction?"
#
# Execution strategy (multi-hop):
#   1. Locate the internal `type_id` for both "borrowed" and "other" allowance
#      categories via `find_allowance_type()` – this decouples business labels
#      from the physical IDs stored in the DB.
#   2. Fetch the 2018 dollar amounts (USD millions) for each `type_id` using
#      `get_allowance_amount_by_type_id()`.
#   3. Compute the ratio (borrowed ÷ other) with one-decimal precision through
#      `calculate_percentage()`.
#   4. Persist the result to the path supplied via `--output`.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute 2018 borrowed-to-other AFUDC allowance percentage using "
            "the augmented tool-set."),
    )
    parser.add_argument("--output", required=True, help="File to store the final answer.")
    args = parser.parse_args()

    # 1) Resolve type identifiers
    borrowed_meta = find_allowance_type("borrowed")
    other_meta = find_allowance_type("other")

    borrowed_type_id = borrowed_meta["type_id"]
    other_type_id = other_meta["type_id"]

    # 2) Pull 2018 amounts
    borrowed_2018 = get_allowance_amount_by_type_id(2018, borrowed_type_id)
    other_2018 = get_allowance_amount_by_type_id(2018, other_type_id)

    # 3) Compute ratio (one decimal place)
    answer = calculate_percentage(borrowed_2018, other_2018, decimals=1)

    # 4) Output
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
