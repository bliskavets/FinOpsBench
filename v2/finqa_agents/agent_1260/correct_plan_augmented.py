import argparse

# Import high-level tools that abstract every DB interaction and computation
from tools_augmented import (
    get_latest_two_years,
    get_measurement_value,
    compute_percentage_change,
)


MEASUREMENT_NAME = "DVA_SENSITIVITY_1BP"  # human-readable key used throughout the augmented DB


def main() -> None:
    """Compute the YoY percentage change in DVA sensitivity (1-bp) between the
    latest two calendar years available in the augmented database.
    """

    parser = argparse.ArgumentParser(
        description="Derive the required percentage change using only the public tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which two years we should compare (fully abstracted)
    # ------------------------------------------------------------------
    prev_year, curr_year = get_latest_two_years(MEASUREMENT_NAME)

    # ------------------------------------------------------------------
    # 2. Fetch the measurement values for those two years
    # ------------------------------------------------------------------
    prev_value = get_measurement_value(MEASUREMENT_NAME, prev_year)
    curr_value = get_measurement_value(MEASUREMENT_NAME, curr_year)

    # ------------------------------------------------------------------
    # 3. Compute the percentage change (curr vs prev)
    # ------------------------------------------------------------------
    answer = compute_percentage_change(prev_value, curr_value)

    # ------------------------------------------------------------------
    # 4. Persist the result so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
