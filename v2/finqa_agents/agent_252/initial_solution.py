import argparse
import re

SCENARIO_TABLE = """
|( in millions )|2010|2009|
|-|-|-|
|cash performance bonds|$ 3717.0|$ 5834.6|
|cash guaranty fund contributions|231.8|102.6|
|cross-margin arrangements|79.7|10.6|
|performance collateral for delivery|10.0|34.1|
|total|$ 4038.5|$ 5981.9|
"""

def extract_value(row_name: str, year: str = "2010") -> float:
    """Extract the numeric value for a given row and year from the markdown table."""
    # Create regex that captures row starting with |row_name|
    pattern = rf"\|\s*{re.escape(row_name)}\s*\|([^|]+)\|"  # first capture is the 2010 column
    match = re.search(pattern, SCENARIO_TABLE, re.IGNORECASE)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table")
    raw_value = match.group(1).strip()
    # remove $ and commas and spaces
    raw_value = raw_value.replace("$", "").replace(",", "").strip()
    return float(raw_value)

def main(output_path: str):
    # Extract required numbers for 2010
    cash_perf_bonds = extract_value("cash performance bonds")
    cash_guaranty = extract_value("cash guaranty fund contributions")
    total = extract_value("total")

    numerator = cash_perf_bonds + cash_guaranty
    percentage = round(numerator / total * 100, 1)  # one decimal place as presented

    answer = f"{percentage}%"

    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()
    main(args.output)