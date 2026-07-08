import argparse, re, math, json, sys, textwrap

def extract_numbers_from_table(table_text: str, row_keyword: str):
    """Return list of numbers (as floats) that appear in the given row."""
    for line in table_text.splitlines():
        # remove leading and trailing spaces
        stripped = line.strip()
        if stripped.lower().startswith(f"|{row_keyword.lower()}"):
            # split by pipe and extract dollar amounts
            cells = [c.strip() for c in stripped.strip('|').split('|')]
            # Skip the first cell (row header)
            numbers = []
            for cell in cells[1:]:
                match = re.search(r"([\d,]+(?:\.\d+)?)", cell.replace('$', '').replace(',', ''))
                if match and match.group(1):
                    numbers.append(float(match.group(1)))
            return numbers
    raise ValueError(f"Row with keyword '{row_keyword}' not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The table extracted from the scenario description (verbatim, including formatting)
    table_text = textwrap.dedent("""
    | |2019|2020|2021|2022|2023|2024 2013 2028|
    |-| -|-|-|-|-|-|
    |qualified defined benefit pension plans|$ 2350|$ 2390|$ 2470|$ 2550|$ 2610|$ 13670|
    |retiree medical and life insurance plans|170|180|180|180|170|810|
    """)

    # Extract the numbers for the qualified defined benefit pension plans row
    numbers = extract_numbers_from_table(table_text, 'qualified defined benefit pension plans')

    # According to common financial disclosure format, the first five numbers correspond to 2019-2023 (single year)
    # and the last number is an aggregate for 2024-2028. We need the ratio of the aggregate period (index -1)
    # compared to the 2019 payment (index 0).
    payment_2019 = numbers[0]
    payment_2024_2028 = numbers[-1]

    ratio = payment_2024_2028 / payment_2019

    # Round to two decimal places as in the expected answer (5.82)
    ratio_rounded = round(ratio, 2)

    # Write the result as string
    with open(args.output, 'w') as f:
        f.write(str(ratio_rounded))

if __name__ == '__main__':
    main()