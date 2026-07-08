import argparse
from tools import (
    list_fleet_business_lines,
    vehicle_count_for_business,
    compute_ratio,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the residential to large-container industrial fleet ratio using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Discover what business lines are available (demonstrates multi-hop usage)
    business_lines = list_fleet_business_lines()

    # 2. Retrieve the counts for the two lines relevant to the question
    target_numerator = "residential"
    target_denominator = "large-container industrial"

    if target_numerator not in business_lines or target_denominator not in business_lines:
        raise RuntimeError("Required business lines are missing from the database.")

    residential_count = vehicle_count_for_business(target_numerator)
    industrial_count = vehicle_count_for_business(target_denominator)

    # 3. Compute the formatted ratio using the helper tool
    answer = compute_ratio(residential_count, industrial_count, decimals=1)

    # 4. Persist the result for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
