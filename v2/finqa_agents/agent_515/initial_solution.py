import argparse
import re
import json

TABLE_STR = """
|rating equivalent december 31 ( in millions except ratios )|rating equivalent exposure net of all collateral|rating equivalent % (  % ) of exposure net of all collateral|exposure net of all collateral|% (  % ) of exposure net of all collateral|
|-|-|-|-|-|
|aaa/aaa to aa-/aa3|$ 19202|32% ( 32 % )|$ 12953|25% ( 25 % )|
|a+/a1 to a-/a3|13940|24|12930|25|
|bbb+/baa1 to bbb-/baa3|19008|32|15220|30|
|bb+/ba1 to b-/b3|6384|11|6806|13|
|ccc+/caa1 and below|837|1|3415|7|
|total|$ 59371|100% ( 100 % )|$ 51324|100% ( 100 % )|
"""

def extract_value(row_name: str) -> float:
    """Extract the numeric exposure for the given rating row (first numeric column).
    We only look at the first exposure figure which corresponds to year 2014.
    """
    # Build regex pattern to find the row
    pattern = rf"\|{re.escape(row_name)}\|([^|]+)\|"
    m = re.search(pattern, TABLE_STR, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Row '{row_name}' not found in table")
    cell = m.group(1).strip()
    # Remove $ sign, percent signs, commas, spaces
    cell_clean = re.sub(r"[^0-9.]+", "", cell)
    if cell_clean == "":
        raise ValueError(f"Could not parse numeric value for row '{row_name}' from cell '{cell}'")
    return float(cell_clean)


def compute_ratio():
    value_aaa = extract_value("aaa/aaa to aa-/aa3")
    value_a = extract_value("a+/a1 to a-/a3")
    if value_a == 0:
        raise ZeroDivisionError("Denominator is zero when computing ratio")
    ratio = value_aaa / value_a
    # As per typical financial presentation, round to one decimal place
    return round(ratio, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of derivative receivables exposure between rating categories.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    ratio = compute_ratio()

    # Convert to string, ensure consistent formatting (e.g., '1.4')
    answer_str = f"{ratio}"
    with open(args.output, "w") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()