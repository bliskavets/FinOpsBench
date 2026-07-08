import argparse
from typing import Optional
import tools  # Import the helper tool layer created in step 3


COMCAST_KEYWORDS = ("comcast", "class a")
SP500_KEYWORDS = ("s&p", "500")
TARGET_YEAR = 2015


def _find_index_by_keywords(keywords) -> Optional[str]:
    """Return the (first) index name whose lowercase form contains *all* keywords."""
    for idx_name in tools.list_available_indices():
        idx_low = idx_name.lower()
        if all(kw in idx_low for kw in keywords):
            return idx_name
    return None


def compute_difference() -> str:
    """Core logic that discovers the needed indices via the tool layer and computes the diff."""
    # 1. Discover the exact canonical names recorded in the DB using list_available_indices.
    comcast_index = _find_index_by_keywords(COMCAST_KEYWORDS)
    sp500_index = _find_index_by_keywords(SP500_KEYWORDS)

    if comcast_index is None or sp500_index is None:
        raise RuntimeError("Could not locate the required indices in the database.")

    # 2. (Optional) sanity-check that the desired year is present for both.
    if TARGET_YEAR not in tools.list_years_for_index(comcast_index):
        raise RuntimeError(f"Year {TARGET_YEAR} not found for {comcast_index}.")
    if TARGET_YEAR not in tools.list_years_for_index(sp500_index):
        raise RuntimeError(f"Year {TARGET_YEAR} not found for {sp500_index}.")

    # 3. Retrieve cumulative returns for both indices.
    comcast_val = tools.get_cumulative_return(comcast_index, TARGET_YEAR)
    sp_val = tools.get_cumulative_return(sp500_index, TARGET_YEAR)

    # 4. Compute the integer difference and format as a percentage string.
    diff = round(comcast_val - sp_val)
    return f"{diff}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_difference()

    # Persist the answer for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
