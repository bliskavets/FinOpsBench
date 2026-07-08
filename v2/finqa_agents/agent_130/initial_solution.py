import argparse
import re

def extract_fair_values(table_text):
    """Extract the three weighted-average fair value numbers from the table.
    Returns them in the order they appear in the row (assumed 2010, 2009, 2008)."""
    # locate the specific row
    pattern_row = re.compile(r"\|\s*weighted average fair value of options granted\s*\|(.*?)\n", re.IGNORECASE)
    m = pattern_row.search(table_text)
    if not m:
        raise ValueError("Could not find the required row in the table text.")

    # the captured group contains the rest of the cells separated by '|'
    row_cells = m.group(1).split('|')

    # gather all numeric values (with optional $ sign and possible spaces)
    values = []
    for cell in row_cells:
        nums = re.findall(r"[-+]?[0-9]*\.?[0-9]+", cell)
        # keep only the first numeric value in the cell if any
        if nums:
            values.append(float(nums[0]))
    if len(values) < 3:
        raise ValueError("Expected at least three numeric values in the row.")
    return values[:3]  # first three correspond to 2010, 2009, 2008


def calculate_growth_rate(curr, prev):
    """Return growth rate from prev to curr as a percentage rounded to one decimal."""
    rate = (curr - prev) / prev * 100
    # Round to one decimal (to match -44.9%)
    return round(rate, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute growth rate for weighted average fair value 2009.")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written')
    args = parser.parse_args()

    # The (slightly cleaned) table text from the scenario
    table_text = """
|2009|year ended december 31 2010 2009|year ended december 31 2010 2009|year ended december 31 2010|
|-|-|-|-|
|weighted average fair value of options granted|$ 3.82|$ 3.16|$ 5.73|
|weighted average risk-free interest rates|2.40% ( 2.40 % )|2.54% ( 2.54 % )|3.13% ( 3.13 % )|
|weighted average expected option lives ( in years )|6.25|6.25|6.38|
|weighted average expected volatility|37.98% ( 37.98 % )|45.81% ( 45.81 % )|26.16% ( 26.16 % )|
|weighted average expected dividend yield|4.21% ( 4.21 % )|5.48% ( 5.48 % )|4.33% ( 4.33 % )|
"""

    # Extract fair values in assumed order: [2010, 2009, 2008]
    fair_values = extract_fair_values(table_text)
    value_2010, value_2009, value_2008 = fair_values

    # We need growth rate for 2009 (i.e., change from 2008 to 2009)
    growth_rate_2009 = calculate_growth_rate(value_2009, value_2008)

    answer = f"{growth_rate_2009}%"

    # Write the answer to the output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
