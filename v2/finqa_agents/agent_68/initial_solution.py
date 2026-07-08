import argparse
import re
import json

SCENARIO_WITH_TABLE = """
|in millions of dollars|december 31 2008|december 31 2007|
|-|-|-|
|carrying amount reported on the consolidated balance sheet|$ 4273|$ 6392|
|aggregate fair value in excess of unpaid principal balance|$ 138|$ 136|
|balance on non-accrual loans or loans more than 90 days past due|$ 9|$ 17|
|aggregate unpaid principal balance in excess of fair value for non-accrual loans or loans more than 90 days pastdue|$ 2|$ 2014|
"""

def extract_carrying_amounts(table_text: str):
    """Extract the two numbers (2008, 2007) for the carrying amount row."""
    pattern = re.compile(r"carrying amount reported on the consolidated balance sheet\|\$?\s*([\d,]+)\|\$?\s*([\d,]+)")
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Unable to locate carrying amount row in the provided table text")
    amt_2008_str, amt_2007_str = match.groups()
    # Remove commas if present and convert to integers (millions)
    amt_2008 = int(amt_2008_str.replace(",", ""))
    amt_2007 = int(amt_2007_str.replace(",", ""))
    return amt_2008, amt_2007

def compute_change(amt_2008: int, amt_2007: int) -> int:
    """Return the change from 2007 to 2008 (2008 minus 2007)."""
    return amt_2008 - amt_2007

def main(output_path: str):
    amt_2008, amt_2007 = extract_carrying_amounts(SCENARIO_WITH_TABLE)
    change = compute_change(amt_2008, amt_2007)
    # Write the answer as a plain string
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(change))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the change in carrying amount reported on the consolidated balance sheet from 2007 to 2008.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()
    main(args.output)
