import argparse
import re

TABLE = """
|industrial coatings|$ 2921|$ 2818|$ 284|$ 338|
|performance and applied coatings|2668|2478|464|451|
|optical and specialty materials|867|805|158|186|
|commodity chemicals|1531|1229|313|113|
|glass|2214|2183|123|166|
"""

def extract_numbers(row: str):
    """Given a pipe-separated row, return a list of numbers stripped of currency
    signs, commas and whitespace."""
    cells = [c.strip() for c in row.strip().split('|') if c.strip()]
    # Drop the first cell (segment name)
    numbers = []
    for c in cells[1:]:
        # Remove $ and commas and parentheses if any
        cleaned = re.sub(r'[\$,]', '', c)
        if cleaned:
            try:
                numbers.append(float(cleaned))
            except ValueError:
                pass  # ignore non-numeric
    return numbers

def get_operating_income_return(segment: str):
    pattern = re.compile(rf"\|{re.escape(segment)}\|.*")
    match = None
    for line in TABLE.strip().split('\n'):
        if pattern.match(line.lower()):
            match = line
            break
    if not match:
        raise ValueError(f"Segment '{segment}' not found in table")

    numbers = extract_numbers(match)
    # According to the table structure:
    # numbers[0] -> net sales 2005
    # numbers[2] -> segment income 2005
    net_sales_2005 = numbers[0]
    segment_income_2005 = numbers[2]
    return segment_income_2005 / net_sales_2005 * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    segment_name = 'performance and applied coatings'
    operating_income_return = get_operating_income_return(segment_name)
    # Round to one decimal place as shown in the expected answer
    answer = f"{operating_income_return:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()