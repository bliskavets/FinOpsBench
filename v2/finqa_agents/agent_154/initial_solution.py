import argparse
import re

# The markdown table as provided in the scenario description
TABLE_MD = """
||2016|2015|2014|
|-|-|-|-|
|fair value per option granted|$ 15.01|$ 12.04|$ 11.03|
"""

def _extract_number(cell: str) -> float:
    """Extracts a float number from a table cell like '$ 15.01'."""
    match = re.search(r"[-+]?\d*\.?\d+", cell.replace(",", ""))
    if not match:
        raise ValueError(f"Cannot extract number from cell: {cell}")
    return float(match.group())


def calculate_percent_change(table_md: str) -> str:
    """Parses the markdown table and returns the percent change string."""
    lines = [ln.strip() for ln in table_md.splitlines() if ln.strip()]
    # Find the line containing the row label we need
    target_line = None
    for ln in lines:
        # We deliberately ignore the separator line with dashes
        if ln.lower().startswith('|fair value per option granted'):
            target_line = ln
            break
    if not target_line:
        raise ValueError("Target row not found in the table")

    # Split the markdown row into cells
    cells = [c.strip() for c in target_line.split('|')]
    # Layout: ['', 'fair value per option granted', 'value_2016', 'value_2015', 'value_2014', '']
    value_2016 = _extract_number(cells[2])
    value_2015 = _extract_number(cells[3])

    # Percent change from 2015 to 2016
    percent_change = (value_2016 - value_2015) / value_2015 * 100
    # Round to one decimal place following conventional rounding rules
    percent_change_rounded = round(percent_change, 1)
    return f"{percent_change_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percent change in fair value per option granted from 2015 to 2016.")
    parser.add_argument('--output', required=True, help='Path to the output file to write the answer.')
    args = parser.parse_args()

    answer = calculate_percent_change(TABLE_MD)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()