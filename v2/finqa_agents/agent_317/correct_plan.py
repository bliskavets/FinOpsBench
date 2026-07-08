import argparse
from tools import fetch_segment_id, fetch_useful_life_by_segment_id

SEGMENT_NAME = "Transportation and Construction Solutions"
SOFTWARE_ASSET = "software"
OTHER_INTANGIBLE_ASSET = "other intangible assets"

def compute_difference() -> str:
    """Compute the requested difference in useful lives (years) as a string."""
    # 1. Resolve the primary-key ID for the target segment.
    seg_id = fetch_segment_id(SEGMENT_NAME)

    # 2. Fetch the weighted-average useful lives for both asset classes.
    software_life = fetch_useful_life_by_segment_id(seg_id, SOFTWARE_ASSET)
    other_life = fetch_useful_life_by_segment_id(seg_id, OTHER_INTANGIBLE_ASSET)

    # 3. Compute the difference (other – software) and return as string.
    return str(other_life - software_life)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    answer = compute_difference()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
