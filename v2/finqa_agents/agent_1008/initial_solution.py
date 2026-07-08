import argparse
import re
import sys

# The scenario description including the markdown table. In a real setting the description
# would be supplied separately. For the purpose of the initial solution we embed it so
# that we can demonstrate how the correct answer is programmatically derived **from the
# text of the table**, not hard-coded.

SCENARIO_TEXT = """
zimmer holdings , inc .
2013 form 10-k annual report notes to consolidated financial statements ( continued ) unrealized gains and losses on cash flow hedges , unrealized gains and losses on available-for-sale securities and amortization of prior service costs and unrecognized gains and losses in actuarial assumptions .
...
----
Table:

|for the years ended december 31,|2013|2012|2011|
|-|-|-|-|
|stock options|$ 24.7|$ 32.4|$ 41.7|
|rsus and other|23.8|22.6|18.8|
|total expense pre-tax|48.5|55.0|60.5|
|tax benefit related to awards|-15.6 ( 15.6 )|-16.6 ( 16.6 )|-17.8 ( 17.8 )|
|total expense net of tax|$ 32.9|$ 38.4|$ 42.7|
----
share-based compensation cost capitalized as part of inventory for the years ended december 31 , 2013 , 2012 and 2011 was $ 4.1 million , $ 6.1 million , and $ 8.8 million , respectively .
"""


def extract_net_of_tax_values(text: str):
    """Extract the three numeric values (2013, 2012, 2011) that appear in the
    'total expense net of tax' row of the markdown table in the scenario text.
    Returns them as a tuple of floats in the same order they appear (2013, 2012, 2011).
    """
    # Find the row that starts with a pipe followed by 'total expense net of tax'.
    row_match = re.search(r"\|\s*total expense net of tax\s*\|([^\n]+)\n", text, re.IGNORECASE)
    if not row_match:
        raise ValueError("Could not find the 'total expense net of tax' row in the text.")

    # The part of the line after the first pipe contains the three cell values separated by '|'.
    cells_segment = row_match.group(1)
    # Split by '|' and clean up each cell to extract the numeric value.
    cells = [c.strip() for c in cells_segment.split('|')]
    if len(cells) < 3:
        raise ValueError("Expected at least three columns of numeric data for 2013, 2012, 2011.")

    def cell_to_float(cell: str) -> float:
        # Remove dollar signs, parentheses, commas, and any non-numeric trailing characters.
        cleaned = re.sub(r"[^0-9.\-]", "", cell)
        return float(cleaned) if cleaned else 0.0

    values = tuple(cell_to_float(c) for c in cells[:3])  # 2013, 2012, 2011
    return values


def calculate_percentage_change(old_value: float, new_value: float) -> int:
    """Calculate the percentage change from old_value to new_value and round to the nearest integer."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    change = (new_value - old_value) / old_value * 100
    return round(change)


def main():
    parser = argparse.ArgumentParser(description="Compute the answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    # Step 1: extract the numeric values for 2013, 2012, 2011.
    val_2013, val_2012, val_2011 = extract_net_of_tax_values(SCENARIO_TEXT)

    # Step 2: compute percentage change between 2011 (old) and 2012 (new).
    pct_change = calculate_percentage_change(val_2011, val_2012)

    answer = f"{pct_change}%"  # format as string with percent sign.

    # Write the answer to the designated output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()