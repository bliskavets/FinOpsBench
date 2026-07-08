import argparse

from tools_augmented import (
    fetch_segment_id,
    fetch_asset_type_id,
    fetch_useful_life_metric,
)

SEGMENT_NAME = "Transportation and Construction Solutions"
SOFTWARE_ASSET = "software"
OTHER_INTANGIBLE_ASSET = "other intangible assets"
DEFAULT_METRIC = "weighted_average"

def compute_difference() -> str:
    """Return the requested difference (in years) as a *string*."""
    # 1️⃣ Map the human-readable segment name to its internal numeric ID.
    seg_id = fetch_segment_id(SEGMENT_NAME)

    # 2️⃣ Obtain numeric IDs for the two asset categories of interest.
    software_id = fetch_asset_type_id(SOFTWARE_ASSET)
    other_id = fetch_asset_type_id(OTHER_INTANGIBLE_ASSET)

    # 3️⃣ Retrieve the weighted-average useful-life metric for each asset type.
    software_life = fetch_useful_life_metric(seg_id, software_id, DEFAULT_METRIC)
    other_life = fetch_useful_life_metric(seg_id, other_id, DEFAULT_METRIC)

    # 4️⃣ Compute and return the difference (other – software) as a string.
    return str(other_life - software_life)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_difference()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
