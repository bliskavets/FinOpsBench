import argparse
import re

table_str = """
|rating equivalent december 31 ( in millions except ratios )|rating equivalent exposure net of all collateral|rating equivalent % (  % ) of exposure netof all collateral|exposure net of all collateral|% (  % ) of exposure netof all collateral|
|-|-|-|-|-|
|aaa/aaa to aa-/aa3|$ 11449|28% ( 28 % )|$ 10371|24% ( 24 % )|
|a+/a1 to a-/a3|8505|20|10595|25|
|bbb+/baa1 to bbb-/baa3|13127|32|13807|32|
|bb+/ba1 to b-/b3|7308|18|7500|17|
|ccc+/caa1 and below|984|2|824|2|
|total|$ 41373|100% ( 100 % )|$ 43097|100% ( 100 % )|
"""

def extract_numeric(value_str: str) -> int:
    """Remove non-numeric characters (except minus and dot) and convert to int"""
    # Remove dollar signs, commas, percentage symbols and spaces
    cleaned = re.sub(r"[^0-9.-]", "", value_str)
    if cleaned == "":
        raise ValueError(f"No numeric value found in '{value_str}'")
    return int(float(cleaned))


def compute_ratio(table: str) -> float:
    lines = [ln for ln in table.strip().splitlines() if ln.startswith('|')]
    # skip header rows (first 2 lines)
    data_lines = lines[2:]  # assuming first two rows are header and separator

    aaa_value, a_value = None, None

    for line in data_lines:
        # split by '|' and strip spaces
        cols = [c.strip() for c in line.strip('|').split('|')]
        if not cols:
            continue
        rating = cols[0].lower()
        # 2016 exposure net of all collateral is column index 1
        if len(cols) < 2:
            continue
        exposure_2016_raw = cols[1]

        if 'aaa' in rating and 'aa' in rating:
            aaa_value = extract_numeric(exposure_2016_raw)
        elif rating.startswith('a+/a1') or rating.startswith('a+/a1 to a-/a3') or 'a+/a1' in rating:
            a_value = extract_numeric(exposure_2016_raw)

    if aaa_value is None or a_value is None:
        raise ValueError("Required rows not found in the table.")

    ratio = aaa_value / a_value
    # round to 2 decimal places as per answer format
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio for JPMorgan derivatives exposure 2016.")
    parser.add_argument('--output', required=True, help='Path to output file to write the answer')
    args = parser.parse_args()

    ratio = compute_ratio(table_str)
    with open(args.output, 'w') as f:
        f.write(str(ratio))

if __name__ == "__main__":
    main()
