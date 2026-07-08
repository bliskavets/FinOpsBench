import argparse
import re

def extract_numbers_from_table(table_str, target_row):
    """Extract numeric values (as ints) from the target row in a markdown table."""
    for line in table_str.splitlines():
        # each markdown row starts with a pipe
        if not line.strip().startswith('|'):
            continue
        # split by pipe and strip
        cells = [c.strip() for c in line.split('|')[1:-1]]  # discard first and last empty after split
        if not cells:
            continue
        if cells[0].lower() == target_row.lower():
            # remaining cells are the numbers for 2013, 2012, 2011 respectively
            numbers = []
            for cell in cells[1:]:
                # remove everything except digits
                digits = re.sub(r'[^0-9]', '', cell)
                if digits:
                    numbers.append(int(digits))
            return numbers
    raise ValueError(f"Row '{target_row}' not found in table")

def main(output_path: str):
    scenario_with_table = """
|in millions|year ended december 2013|year ended december 2012|year ended december 2011|
|-|-|-|-|
|residential mortgages|$ 29772|$ 33755|$ 40131|
|commercial mortgages|6086|300|2014|
|other financial assets|2014|2014|269|
|total|$ 35858|$ 34055|$ 40400|
|cash flows on retained interests|$ 249|$ 389|$ 569|
"""

    numbers = extract_numbers_from_table(scenario_with_table, 'cash flows on retained interests')
    total = sum(numbers)
    answer = str(total)

    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)