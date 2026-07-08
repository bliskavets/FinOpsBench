import argparse
import re

TABLE_STR = """
| |year ended january 1 2006|year ended january 2 2005|
|-|-|-|
|revenue|$ 73501|$ 50583|
|net loss|-6234 ( 6234 )|-9965 ( 9965 )|
|net loss per share basic and diluted|-0.15 ( 0.15 )|-0.27 ( 0.27 )|
"""


def extract_revenues(table_str: str):
    """Parse the revenue numbers for 2006 and 2005 from the markdown table."""
    # Find the line that starts with |revenue|
    revenue_line = None
    for line in table_str.splitlines():
        if line.lower().startswith('|revenue'):
            revenue_line = line
            break
    if revenue_line is None:
        raise ValueError("Revenue row not found in table.")

    # Split the markdown cells
    cells = [cell.strip() for cell in revenue_line.strip('|').split('|')]
    # After stripping, cells[0] is the label, cells[1] is 2006, cells[2] is 2005
    rev_2006_raw = cells[1]
    rev_2005_raw = cells[2]

    # Extract numbers using regex (digits only)
    rev_2006 = int(re.sub(r'[^0-9]', '', rev_2006_raw))
    rev_2005 = int(re.sub(r'[^0-9]', '', rev_2005_raw))

    return rev_2006, rev_2005


def calculate_growth_percentage(new_value: int, old_value: int) -> float:
    """Calculate percent growth rounded to one decimal place."""
    growth = (new_value - old_value) / old_value * 100.0
    return round(growth, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute revenue growth percent from 2005 to 2006.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    revenue_2006, revenue_2005 = extract_revenues(TABLE_STR)
    growth_percent = calculate_growth_percentage(revenue_2006, revenue_2005)
    answer = f"{growth_percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()