import argparse
import re
import sys

# The scenario table copied directly from the prompt. In a real setting this would
# be supplied externally, but for building the deterministic baseline solution we
# embed the exact snippet and parse the figures from it.
TABLE_TEXT = """
||2012|2011|
|-|-|-|
|indefinite-life intangible asset 2014pullmantur trademarks and trade names|$ 218883|$ 225679|
|impairment charge|-17356 ( 17356 )|2014|
|foreign currency translation adjustment|3339|-6796 ( 6796 )|
|total|$ 204866|$ 218883|
"""

def extract_intangible_totals(table_markdown: str):
    """Return the 2012 and 2011 total intangible asset figures as integers.

    The implementation uses a simple regular expression that searches for the
    row that starts with "|total|" and captures the two monetary amounts that
    follow (for 2012 and 2011 respectively).
    """
    # The numbers we need are in the row that begins with |total|
    # Example row: |total|$ 204866|$ 218883|
    pattern = r"\|total\|\$\s*([0-9,]+)\|\$\s*([0-9,]+)\|"
    match = re.search(pattern, table_markdown)
    if not match:
        raise ValueError("Could not find the total intangible asset row in the table text.")

    value_2012_str, value_2011_str = match.groups()
    # remove potential commas and convert to int
    value_2012 = int(value_2012_str.replace(",", ""))
    value_2011 = int(value_2011_str.replace(",", ""))
    return value_2012, value_2011

def compute_average(value1: int, value2: int) -> float:
    """Return the arithmetic mean of two numeric values as a float."""
    return (value1 + value2) / 2.0

def main():
    parser = argparse.ArgumentParser(description="Compute the average of intangible assets (in thousands) for 2011-2012.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    # Extract the relevant numbers from the table
    total_2012, total_2011 = extract_intangible_totals(TABLE_TEXT)

    # Compute the average (values are already 'in thousands' per the question)
    avg_intangibles = compute_average(total_2012, total_2011)

    # Write the answer as a plain string
    with open(args.output, "w", encoding="utf-8") as f:
        # Ensure we preserve a single decimal since the expected answer has .5
        f.write(str(avg_intangibles))

if __name__ == "__main__":
    main()
