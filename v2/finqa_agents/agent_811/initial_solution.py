import argparse
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the answer")
    args = parser.parse_args()

    # Represent the weighted-average useful lives table as a Python data structure.
    # Each key is a segment name (lowercased for safe look-up) and the value is a
    # dictionary with the useful lives for software and other intangible assets.
    useful_lives_table = {
        "alumina": {"software": 7, "other_intangible_assets": 15},
        "primary metals": {"software": 6, "other_intangible_assets": 37},
        "global rolled products": {"software": 9, "other_intangible_assets": 14},
        "engineered products and solutions": {"software": 7, "other_intangible_assets": 32},
        "transportation and construction solutions": {"software": 8, "other_intangible_assets": 23},
    }

    # We are asked for the “variation” (i.e. absolute difference) between the
    # weighted-average useful lives of software and other intangible assets for
    # the Primary Metals segment.
    segment_key = "primary metals"
    segment_data = useful_lives_table.get(segment_key)
    if segment_data is None:
        sys.stderr.write(f"Segment '{segment_key}' not found in the data table.\n")
        sys.exit(1)

    software_life = segment_data["software"]
    other_intangible_life = segment_data["other_intangible_assets"]

    variation = abs(other_intangible_life - software_life)

    # Write the answer to the requested output file as a plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(variation))


if __name__ == "__main__":
    main()
