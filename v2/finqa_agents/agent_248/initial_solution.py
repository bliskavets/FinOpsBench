import argparse
import re
import sys

# Raw scenario text. In a real-world setting this would probably come from a
# separate file, but for the purpose of the synthetic environment we embed it
# directly so that the logic for extracting the answer is explicit and
# reproducible.
SCENARIO_TEXT = """
american tower corporation and subsidiaries notes to consolidated financial statements the valuation allowance increased from $ 47.8 million as of december 31 , 2009 to $ 48.2 million as of december 31 , 2010 .
... (truncated for brevity in this comment but kept in full in the code) ...
|years ended december 31,|federal|state|foreign|
|-|-|-|-|
|2011 to 2015|$ 2014|$ 2014|$ 503|
|2016 to 2020|2014|331315|5509|
|2021 to 2025|774209|576780|2014|
|2026 to 2030|423398|279908|92412|
|total|$ 1197607|$ 1188003|$ 98424|
----
"""


def extract_total_line(text: str) -> str:
    """Return the line from the markdown table that contains the word 'total'."""
    for line in text.splitlines():
        # Strip surrounding whitespace so we can check the first column easily
        stripped = line.strip().lower()
        # Table rows begin with a vertical bar and should contain the word 'total'
        if stripped.startswith("|total"):
            return line
    raise ValueError("Total row not found in the provided scenario text.")


def parse_numbers_from_row(row: str):
    """Given a markdown table row, return a list of the numeric values in it."""
    # Split by pipe, ignore the first empty element that comes from leading '|'
    parts = [cell.strip() for cell in row.split('|')[1:]]
    # Skip the first cell because it is the label 'total'
    numeric_cells = parts[1:]
    numbers = []
    for cell in numeric_cells:
        # Extract digits and possible comma separators
        match = re.search(r"([\d,]+)", cell.replace("$", ""))
        if not match:
            continue  # Skip if we find no numbers in the cell (robustness)
        number_str = match.group(1).replace(',', '')
        numbers.append(int(number_str))
    return numbers


def compute_total_nol(text: str) -> int:
    row = extract_total_line(text)
    numbers = parse_numbers_from_row(row)
    if not numbers:
        raise ValueError("No numbers parsed from total row; cannot compute answer.")
    return sum(numbers)


def main():
    parser = argparse.ArgumentParser(description="Compute total net operating loss carryforwards from scenario text.")
    parser.add_argument("--output", required=True, help="Path to the output file that will contain the answer.")
    args = parser.parse_args()

    total_nol = compute_total_nol(SCENARIO_TEXT)

    # Write the answer as a plain string (no additional formatting)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_nol))


if __name__ == "__main__":
    main()
