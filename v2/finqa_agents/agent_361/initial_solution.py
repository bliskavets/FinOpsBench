import argparse
import re

TABLE_STR = """
|in millions|2015|2016|2017|2018|2019|thereafter|
|-|-|-|-|-|-|-|
|lease obligations|$ 142|$ 106|$ 84|$ 63|$ 45|$ 91|
|purchase obligations ( a )|3266|761|583|463|422|1690|
|total|$ 3408|$ 867|$ 667|$ 526|$ 467|$ 1781|
"""


def extract_2015_value(row_name: str) -> int:
    """Extract the 2015 numeric value for the provided row_name from TABLE_STR."""
    # Build a regex that matches a row starting with |<row_name>|
    pattern = rf"\|{re.escape(row_name)}\|([^|]+)\|"
    match = re.search(pattern, TABLE_STR)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in the table.")
    raw_value = match.group(1).strip()
    # Remove $ and commas and spaces
    raw_value = raw_value.replace("$", "").replace(",", "").strip()
    return int(raw_value)


def compute_percentage() -> str:
    lease_2015 = extract_2015_value("lease obligations")
    total_2015 = extract_2015_value("total")
    percentage = lease_2015 / total_2015 * 100
    # Round to nearest whole number as presented in the expected answer
    rounded_pct = round(percentage)
    return f"{rounded_pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file to write the answer to.")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()