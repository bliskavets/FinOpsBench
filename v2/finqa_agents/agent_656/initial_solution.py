import argparse
import re

# Scenario description containing the table. In a real setting this could be read from a file.
SCENARIO_TABLE = """
|balance as of january 1 2006|$ 751|
|-|-|
|additions charged to cost of revenue|1379|
|repairs and replacements|-1134 ( 1134 )|
|balance as of december 31 2006|996|
|additions charged to cost of revenue|4939|
|repairs and replacements|-2219 ( 2219 )|
|balance as of december 30 2007|3716|
|additions charged to cost of revenue|13044|
|repairs and replacements|-8557 ( 8557 )|
|balance as of december 28 2008|$ 8203|
"""

def extract_balance(pattern: str, text: str) -> float:
    """Extract a numeric balance following a given pattern from the markdown table text."""
    regex = re.compile(pattern, re.IGNORECASE)
    match = regex.search(text)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in table text.")
    # remove commas, parentheses, and dollar signs then convert to float
    value_str = match.group(1).replace(',', '').replace(')', '').replace('$', '').strip()
    return float(value_str)

def compute_percentage_change(begin: float, end: float) -> float:
    """Compute percent change from begin to end rounded to one decimal place."""
    if begin == 0:
        raise ValueError("Beginning balance is zero; cannot compute percent change.")
    change_percent = (end - begin) / begin * 100
    # keep one decimal like 32.6
    return round(change_percent, 1)

def main():
    parser = argparse.ArgumentParser(description="Compute percent change for 2006 reserve for product warranties.")
    parser.add_argument('--output', required=True, help='Path to output file for the answer.')
    args = parser.parse_args()

    # Extract beginning and ending balances for 2006
    begin_2006 = extract_balance(r"balance as of january 1 2006\|\$?\s*([0-9]+)", SCENARIO_TABLE)
    end_2006 = extract_balance(r"balance as of december 31 2006\|\$?\s*([0-9]+)", SCENARIO_TABLE)

    percent_change_2006 = compute_percentage_change(begin_2006, end_2006)

    # Format answer exactly as expected (e.g., '32.6%')
    answer = f"{percent_change_2006}%"

    # Write the answer to the output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()