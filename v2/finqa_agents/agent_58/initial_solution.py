import argparse
import re

SCENARIO_TABLE = """
|$ in millions|year ended december 2013|year ended december 2012|year ended december 2011|
|-|-|-|-|
|compensation and benefits|$ 12613|$ 12944|$ 12223|
|brokerage clearing exchange anddistribution fees|2341|2208|2463|
|market development|541|509|640|
|communications and technology|776|782|828|
|depreciation and amortization|1322|1738|1865|
|occupancy|839|875|1030|
|professional fees|930|867|992|
|insurance reserves1|176|598|529|
|other expenses|2931|2435|2072|
|total non-compensation expenses|9856|10012|10419|
|total operating expenses|$ 22469|$ 22956|$ 22642|
|total staff at period-end|32900|32400|33300|
"""

def extract_staff_numbers(table_markdown: str):
    """Parse the markdown table and return staff numbers for 2013 and 2012 as integers."""
    # Find the row that starts with "total staff at period-end"
    for line in table_markdown.splitlines():
        if line.lower().startswith('|total staff at period-end'):
            # Strip leading and trailing pipes then split by pipe
            parts = [p.strip() for p in line.strip('|').split('|')]
            # parts[1] -> 2013, parts[2] -> 2012
            # Remove any non-digit characters
            staff_2013 = int(re.sub(r'[^0-9]', '', parts[1]))
            staff_2012 = int(re.sub(r'[^0-9]', '', parts[2]))
            return staff_2013, staff_2012
    raise ValueError("Row with staff data not found")

def calculate_percentage_change(new: int, old: int, decimals: int = 1) -> str:
    change = (new - old) / old * 100
    rounded = round(change, decimals)
    # Ensure formatting like 1.5%
    if rounded == int(rounded):
        return f"{int(rounded)}%"
    return f"{rounded}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    staff_2013, staff_2012 = extract_staff_numbers(SCENARIO_TABLE)
    answer = calculate_percentage_change(staff_2013, staff_2012)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
