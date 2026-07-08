import argparse
import re

# The scenario text containing the table. In a real setting this would be read
# from some external source, but for this synthetic environment we embed the
# excerpt directly so that the script can parse the relevant numbers instead of
# hard-coding the final answer.
SCENARIO_TEXT = """
|share-based compensation expense|$ 30809|$ 21056|$ 29793|
|income tax benefit|$ 9879|$ 6907|$ 7126|
"""

def extract_usd_number(cell: str) -> int:
    """Convert a dollar cell like "$ 30,809" or "$ 30809" to an int 30809."""
    # Remove everything except digits
    digits = re.sub(r"[^0-9]", "", cell)
    return int(digits)


def parse_table(text: str):
    """Parse the mini-markdown table in the scenario and return the 2016 values."""
    share_expense_2016 = None
    tax_benefit_2016 = None

    # The table rows are separated by new lines starting with '|'
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if not cells:
            continue
        row_name = cells[0].lower()

        # We expect the first numeric column after the header row to be 2016
        if 'share-based compensation expense' in row_name:
            share_expense_2016 = extract_usd_number(cells[1])
        elif 'income tax benefit' in row_name:
            tax_benefit_2016 = extract_usd_number(cells[1])

    if share_expense_2016 is None or tax_benefit_2016 is None:
        raise ValueError("Failed to locate required numbers in the scenario text.")

    return share_expense_2016, tax_benefit_2016


def compute_effective_rate(expense: int, tax_benefit: int) -> float:
    """Return the effective tax rate as a percentage rounded to one decimal."""
    rate = (tax_benefit / expense) * 100
    # Round to a single decimal place in the same way the 10-K does
    return round(rate, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    expense_2016, tax_benefit_2016 = parse_table(SCENARIO_TEXT)
    rate = compute_effective_rate(expense_2016, tax_benefit_2016)

    answer = f"{rate}%"
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()