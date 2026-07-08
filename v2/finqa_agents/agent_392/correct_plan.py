import argparse
from typing import List

# Import tools from tools.py
from tools import get_regions_containing, get_acres_thousands


def compute_total_african_acres_2015() -> int:
    """Return the sum of 2015 net-undeveloped acres (in thousands) for all
    regions whose name contains the word "africa" (case-insensitive).

    According to the data set this will select the rows "other africa" and
    "total africa".  The value for 2015 for each of those rows is then summed.
    The resulting integer is the figure requested in the question.
    """
    year = 2015

    # 1. Discover every region that is related to Africa.
    africa_regions: List[str] = get_regions_containing("africa")

    # 2. Retrieve the acreage for each of those regions in the target year and
    #    build the running total.
    total = 0
    for region in africa_regions:
        acres = get_acres_thousands(region, year)
        if acres is None:
            # If the database doesn’t carry a value for the region/year we just
            # skip it.  (This is defensive; the current dataset does include
            # values for every region/year combination we touch.)
            continue
        total += acres

    return total


def main(output_path: str):
    answer_int = compute_total_african_acres_2015()
    answer_str = str(answer_int)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to answer the finance question using tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)