import argparse
from tools import (
    get_properties_count_for_type,
    get_total_properties_count,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of properties related to seniors housing operating."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be stored.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the raw data we need via the provided tools.
    # ------------------------------------------------------------------
    senior_props = get_properties_count_for_type("seniors housing operating")
    total_props = get_total_properties_count()

    # Basic sanity-check so that a broken database generation is detected
    # early and not silently propagated.
    if senior_props == 0 or total_props == 0:
        raise ValueError("Required numbers could not be fetched from the database.")

    # ------------------------------------------------------------------
    # 2. Convert the raw numbers into the requested percentage.
    # ------------------------------------------------------------------
    answer = calculate_percentage(senior_props, total_props, decimals=1)

    # ------------------------------------------------------------------
    # 3. Persist the answer to the file specified by the caller.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
