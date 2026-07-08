import argparse
import re

SCENARIO = """
||approximate number of vehicles|approximate average age|
|-|-|-|
|residential|7600|7|
|commercial|4300|7|
|industrial|3900|9|
|total|15800|7.5|
"""

def extract_number(row_name: str, table_text: str) -> float:
    """Extract the numeric value from a markdown table row that starts with the given row name."""
    pattern = rf"\|\s*{row_name}\s*\|\s*([0-9,.]+)"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in the provided table text.")
    # Remove commas for thousands separator and convert to float
    num_str = match.group(1).replace(",", "")
    return float(num_str)

def compute_residential_percentage(table_text: str) -> str:
    residential = extract_number("residential", table_text)
    total = extract_number("total", table_text)
    if total == 0:
        raise ZeroDivisionError("Total number of vehicles is zero, cannot compute percentage.")
    percentage = (residential / total) * 100
    # Round to one decimal place as shown in the expected answer (48.1%)
    return f"{percentage:.1f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_residential_percentage(SCENARIO)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()