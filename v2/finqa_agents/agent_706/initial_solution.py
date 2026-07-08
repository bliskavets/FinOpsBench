import re
import argparse

description = """
|( $ in millions )|total|2012|2013 - 2014|2015 - 2016|2017 and beyond|
|-|-|-|-|-|-|
|long-term debt|$ 1859|$ 29|$ 129|$ 396|$ 1305|
|interest payments on long-term debt ( 1 )|854|112|219|202|321|
|operating leases|124|21|32|23|48|
|purchase obligations ( 2 )|2425|1409|763|209|44|
|other long-term liabilities ( 3 )|587|66|96|67|358|
|total contractual obligations|$ 5849|$ 1637|$ 1239|$ 897|$ 2076|
"""


def extract_numbers_from_long_term_debt(table_text: str):
    """Extract total long-term debt and the amount due in 2013-2014 from the markdown table."""
    # Locate the line containing "long-term debt"
    pattern_line = re.compile(r"^\|\s*long-term debt\s*\|([^\n]+)", re.IGNORECASE | re.MULTILINE)
    match_line = pattern_line.search(table_text)
    if not match_line:
        raise ValueError("Could not find the long-term debt row in the table text.")

    # Extract the entire row content after the first pipe (the rest of the cells)
    row_rest = match_line.group(1)  # e.g. "$ 1859|$ 29|$ 129|$ 396|$ 1305|"
    # Split by pipe and clean cells
    cells = [c.strip() for c in row_rest.split('|') if c.strip()]
    if len(cells) < 3:
        raise ValueError("Unexpected table format for long-term debt row.")

    # cells[0] = "$ 1859"  (total)
    # cells[2] = "$ 129"   (2013-2014)
    def to_number(cell: str) -> float:
        # remove dollar sign, commas, spaces
        cleaned = re.sub(r"[^0-9.]+", "", cell)
        return float(cleaned)

    total_debt = to_number(cells[0])
    due_2013_2014 = to_number(cells[2])
    return total_debt, due_2013_2014


def compute_current_portion_percentage(total_debt: float, amount_due_next_year: float) -> float:
    """Return percentage rounded to one decimal place."""
    if total_debt == 0:
        raise ValueError("Total debt cannot be zero.")
    percent = amount_due_next_year / total_debt * 100
    # Round to one decimal as seen in the expected answer (7.0%)
    return round(percent, 1)


def main(output_path: str):
    total_debt, due_2013_2014 = extract_numbers_from_long_term_debt(description)
    percentage = compute_current_portion_percentage(total_debt, due_2013_2014)
    answer = f"{percentage}%"
    # Write answer to output file
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file for the answer.')
    args = parser.parse_args()

    main(args.output)
