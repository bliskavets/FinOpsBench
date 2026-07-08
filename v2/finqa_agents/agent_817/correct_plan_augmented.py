import argparse

# Import ONLY the public abstractions from the augmented toolbox
from tools_augmented import (
    get_second_generation_leasing_costs,
    get_other_deferred_leasing_costs,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Deterministic, hand-coded solution path (mirrors the rationale used
    # in the simpler environment but relies on the *augmented* tool set):
    #   1. For fiscal-year 2015 pull the amount classified as
    #      "second_generation_leasing_costs" (numerator).
    #   2. For the same year pull the amount classified as
    #      "other_deferred_leasing_costs" (denominator).
    #   3. Express step-1 as a percentage of step-2 rounded to one decimal
    #      place followed by a percent sign.
    # ------------------------------------------------------------------

    year = 2015

    leasing_costs = get_second_generation_leasing_costs(year)
    other_deferred = get_other_deferred_leasing_costs(year)

    answer = calculate_percentage(leasing_costs, other_deferred)

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
