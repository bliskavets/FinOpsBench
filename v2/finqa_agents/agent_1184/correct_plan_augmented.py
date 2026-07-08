import argparse
from tools_augmented import (
    get_award_type_id_by_name,
    get_status_id_by_name,
    get_award_count,
    get_weighted_avg_fair_value,
    multiply_numbers,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # STEP-1: Resolve business keys (award type & status) to IDs.
    # --------------------------------------------------------------
    award_type_id = get_award_type_id_by_name("restricted_stock")  # → 1
    status_id = get_status_id_by_name("unvested")                  # → 1

    # --------------------------------------------------------------
    # STEP-2: Pull the numeric facts for the target year (2009).
    # --------------------------------------------------------------
    year = 2009
    unvested_count = get_award_count(year, award_type_id, status_id)
    avg_fair_val  = get_weighted_avg_fair_value(year, award_type_id, status_id)

    # --------------------------------------------------------------
    # STEP-3: Compute the total dollar value via the arithmetic tool.
    # --------------------------------------------------------------
    total_value = multiply_numbers(unvested_count, avg_fair_val)

    # --------------------------------------------------------------
    # STEP-4: Format exactly as the reference answer expects.
    # --------------------------------------------------------------
    answer = f"$ {total_value:,.2f} \n"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
