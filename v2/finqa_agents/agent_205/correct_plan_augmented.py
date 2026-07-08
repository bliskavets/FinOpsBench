import argparse
from typing import List

# Import augmented tool functions
from tools_augmented import (
    list_fiscal_period_labels,
    list_award_type_names,
    sum_fair_values,
    calculate_percentage_change,
)

# Constants defining the logic of the question
NEW_PERIOD_LABEL = "2017"  # numerator
OLD_PERIOD_LABEL = "2016_transition"  # denominator
TARGET_AWARD_TYPES = [
    "restricted stock",
    "performance units",
]  # the two award categories whose totals must be combined


def ensure_identifiers_exist(periods: List[str], award_types: List[str]):
    """Sanity-check that the identifiers required for the computation are present
    in *periods* and *award_types*.  Raises *ValueError* if anything is missing.
    """
    missing_periods = [p for p in (NEW_PERIOD_LABEL, OLD_PERIOD_LABEL) if p not in periods]
    if missing_periods:
        raise ValueError(f"Missing fiscal period labels in DB: {', '.join(missing_periods)}")

    missing_awards = [a for a in TARGET_AWARD_TYPES if a not in award_types]
    if missing_awards:
        raise ValueError(f"Missing award-type names in DB: {', '.join(missing_awards)}")


def main():
    parser = argparse.ArgumentParser(
        description="Compute % change in total fair value of vested awards (RS + PU) from 2016 transition to 2017"
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1. Discover available fiscal periods and award types (first & second hops)
    available_periods = list_fiscal_period_labels()
    available_awards = list_award_type_names()
    ensure_identifiers_exist(available_periods, available_awards)

    # 2. Obtain the summed fair-value for each period across the two award types (third & fourth hops)
    value_new = sum_fair_values(NEW_PERIOD_LABEL, TARGET_AWARD_TYPES)
    value_old = sum_fair_values(OLD_PERIOD_LABEL, TARGET_AWARD_TYPES)

    # 3. Calculate the percentage change (final hop)
    answer = calculate_percentage_change(value_new, value_old)

    # 4. Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
