import argparse
import re

# Scenario table as provided (trimmed to include only the relevant rows for easier parsing)
TABLE_TEXT = """
|as of and for the years ended december 31,|2000|1999|1998|
|-|-|-|-|
|revenues|$ 6241|$ 5960|$ 8091|
|operating income|1989|1839|2079|
|net income|859|62|1146|
|current assets|2423|2259|2712|
|noncurrent assets|13080|15359|19025|
|current liabilities|3370|3637|4809|
|noncurrent liabilities|5927|7536|7356|
|stockholder's equity|6206|6445|9572|
"""


def extract_value(row_name: str) -> float:
    """Extract the 2000 column value for the given row name from TABLE_TEXT."""
    pattern = rf"\|{row_name}\|([^|]+)\|"  # capture the value after the row name
    match = re.search(pattern, TABLE_TEXT)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table")
    raw_value = match.group(1).strip()
    # Remove dollar signs, commas, and any whitespace
    raw_value = raw_value.replace("$", "").replace(",", "").strip()
    return float(raw_value)


def main():
    # Extract 2000 revenues and 2000 stockholder's equity
    revenues_2000 = extract_value("revenues")
    equity_2000 = extract_value("stockholder's equity")

    # Compute revenue per dollar of shareholder equity
    ratio = revenues_2000 / equity_2000
    # Round to two decimal places following typical financial reporting rules
    ratio_rounded = round(ratio, 2)

    # Format as a dollar amount with two decimals (e.g., "$ 1.01")
    answer = f"$ {ratio_rounded:.2f}"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
