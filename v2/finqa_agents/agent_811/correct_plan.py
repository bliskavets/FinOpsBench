import argparse
from tools import get_software_useful_life, get_other_intangible_useful_life


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the final answer will be written")
    args = parser.parse_args()

    # Step 1: Fetch the weighted-average useful life for software for the Primary Metals segment.
    software_life_years = get_software_useful_life("Primary Metals")

    # Step 2: Fetch the weighted-average useful life for other intangible assets for the same segment.
    other_intangible_life_years = get_other_intangible_useful_life("Primary Metals")

    # Step 3: Compute the absolute variation (difference in years).
    variation_years = abs(other_intangible_life_years - software_life_years)

    # Step 4: Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(variation_years))


if __name__ == "__main__":
    main()