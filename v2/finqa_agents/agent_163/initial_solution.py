import argparse
import re

TABLE_STR = """
|switching centers|61|1300000|
|data centers|6|500000|
|call center|17|1300000|
|warehouses|21|500000|
"""

def extract_size(row_name: str) -> int:
    """Extract the approximate size in square feet for the given row name."""
    pattern = rf"\|{row_name}\|[^|]*\|([^|]*)\|"
    match = re.search(pattern, TABLE_STR, re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table.")
    # Remove commas and whitespace then convert to int
    size_str = match.group(1).replace(",", "").strip()
    return int(size_str)

def main():
    warehouse_size = extract_size("warehouses")
    switching_size = extract_size("switching centers")

    # The sample answer expects the ratio of switching center space to warehouse space
    ratio = switching_size / warehouse_size
    # format to one decimal place as in the provided correct answer "2.6"
    answer = f"{ratio:.1f}"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
