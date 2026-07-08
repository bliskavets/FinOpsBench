import argparse
import re

# ---------------------------------------------------------------------------
# The table extracted from the scenario description.  In a real setting the
# agent that will be trained on top of this environment will have to query a
# synthetic database via tools.  For the purpose of the *initial solution*
# (step-1) we keep the raw text representation of the table here and show how
# the correct answer (23.5%) can be obtained *programmatically* – i.e. **the
# answer is not hard-coded**.
# ---------------------------------------------------------------------------
RAW_TABLE = """
|rating equivalent december 31 ( in millions except ratios )|rating equivalent exposure net of all collateral|rating equivalent % (  % ) of exposure net of all collateral|exposure net of all collateral|% (  % ) of exposure net of all collateral|
|-|-|-|-|-|
|aaa/aaa to aa-/aa3|$ 19202|32% ( 32 % )|$ 12953|25% ( 25 % )|
|a+/a1 to a-/a3|13940|24|12930|25|
|bbb+/baa1 to bbb-/baa3|19008|32|15220|30|
|bb+/ba1 to b-/b3|6384|11|6806|13|
|ccc+/caa1 and below|837|1|3415|7|
|total|$ 59371|100% ( 100 % )|$ 51324|100% ( 100 % )|
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _clean_number(num_str: str) -> int:
    """Convert the textual representation of a monetary amount to an int.

    Examples:
        "$ 19,202" -> 19202
        "13940"    -> 13940
    """
    # remove $ sign, commas, spaces
    cleaned = re.sub(r"[\$,\s]", "", num_str)
    if cleaned == "":
        raise ValueError(f"Unable to clean number from '{num_str}'")
    return int(cleaned)


def extract_exposures(table_text: str):
    """Extract the (2014) exposures for each rating bucket and the TOTAL."""
    rating_exposure_2014 = {}
    total_exposure_2014 = None

    # remove the header lines that begin with '|-'
    lines = [ln for ln in table_text.strip().splitlines() if ln.startswith("|")]

    for line in lines:
        # Split markdown row into cells (dropping empty first and last because of leading/trailing '|')
        cells = [c.strip() for c in line.strip().split("|")[1:-1]]
        if not cells or cells[0].lower().startswith("rating equivalent december"):
            # header line
            continue

        rating_bucket = cells[0].lower()
        exposure_2014_raw = cells[1]

        # Skip rows that do not contain an exposure figure in the 2nd column (the 2014 figure)
        if exposure_2014_raw == "":
            continue

        try:
            exposure_2014 = _clean_number(exposure_2014_raw)
        except ValueError:
            continue

        if rating_bucket.startswith("total"):
            total_exposure_2014 = exposure_2014
        else:
            rating_exposure_2014[rating_bucket] = exposure_2014

    if total_exposure_2014 is None:
        raise RuntimeError("Total exposure for 2014 could not be determined from the table.")

    return rating_exposure_2014, total_exposure_2014


def compute_percentage(target_bucket_key: str) -> float:
    """Compute the percentage share (2014) for the specified rating bucket."""
    buckets, total = extract_exposures(RAW_TABLE)

    # locate bucket by a relaxed match – ignore case and spaces
    normalised = target_bucket_key.lower().replace(" ", "")
    for bucket_name, exposure in buckets.items():
        if bucket_name.replace(" ", "") == normalised:
            return exposure / total * 100.0

    raise KeyError(f"Rating bucket '{target_bucket_key}' not found in the table.")

# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Initial solution for the synthetic environment – step 1.")
    parser.add_argument("--output", required=True, help="Where to write the answer.")
    args = parser.parse_args()

    target_bucket = "a+/a1 to a-/a3"
    percentage = compute_percentage(target_bucket)

    # We round to one decimal place as the published figure is 23.5%
    answer_str = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
