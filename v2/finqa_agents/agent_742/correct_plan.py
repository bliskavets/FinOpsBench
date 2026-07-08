import argparse
from tools import list_available_business_lines, get_vehicle_count, compute_ratio


def main():
    parser = argparse.ArgumentParser(description="Use the provided tools to compute the requested vehicle ratio.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # 1. Discover which business lines are present (demonstrates multi-hop use of the tools).
    available_lines = list_available_business_lines()

    target_numerator = "residential"
    target_denominator = "large-container"

    if target_numerator not in available_lines or target_denominator not in available_lines:
        raise ValueError("Required business lines are not present in the database.")

    # 2. Fetch the individual vehicle counts.
    residential_count = get_vehicle_count(target_numerator)
    large_container_count = get_vehicle_count(target_denominator)

    # 3. Compute the ratio with the helper tool.
    ratio = compute_ratio(residential_count, large_container_count, round_to=2)

    # 4. Persist result exactly as expected (string, no extra whitespace).
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
