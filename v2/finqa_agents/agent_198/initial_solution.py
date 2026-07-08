import argparse
import re

SCENARIO = """
|december 31 ( in millions )|2018|2017|
|-|-|-|
|total net of cash collateral|$ 54213|$ 56523|
|liquid securities and other cash collateral held against derivative receivables ( a )|-15322 ( 15322 )|-16108 ( 16108 )|
|total net of all collateral|$ 38891|$ 40415|
"""


def extract_numbers_from_table(table_text):
    """Parse the markdown‐style table to obtain the 2018 and 2017 figures for
    the row that starts with 'total net of cash collateral'. Return them as
    integers (millions of dollars).
    """
    pattern = re.compile(r"^\|\s*total net of cash collateral\s*\|\s*\$?\s*([\d,]+)\s*\|\s*\$?\s*([\d,]+)\s*\|", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Could not find the required row in the table.")
    val_2018_str, val_2017_str = match.groups()
    # Remove commas just in case and convert to int
    val_2018 = int(val_2018_str.replace(',', ''))
    val_2017 = int(val_2017_str.replace(',', ''))
    return val_2018, val_2017


def compute_decrease(val_2018, val_2017):
    """Return the decrease from 2017 to 2018 (positive number if decreased)."""
    return val_2017 - val_2018


def main(output_path):
    val_2018, val_2017 = extract_numbers_from_table(SCENARIO)
    decrease = compute_decrease(val_2018, val_2017)
    # Write the answer as a string (no formatting, just the number)
    with open(output_path, 'w') as f:
        f.write(str(decrease))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute decrease in total net of cash collateral between 2017 and 2018.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
