import argparse
import re

def parse_table(table_str):
    """Parses the markdown style table and returns a dict year->amount (int, thousands)."""
    year_amount = {}
    # Each row like: |2017|$ 307403|
    pattern = re.compile(r"\|(\d{4})\|\$\s*([\d,]+)\|")
    for line in table_str.splitlines():
        m = pattern.search(line)
        if m:
            year = int(m.group(1))
            amount = int(m.group(2).replace(',', ''))  # Already in thousands unit
            year_amount[year] = amount
    return year_amount


def compute_next_three_years_total(year_amount_dict, start_year):
    """Sums the amounts for start_year, start_year+1, start_year+2."""
    total = 0
    for y in range(start_year, start_year + 3):
        total += year_amount_dict.get(y, 0)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    # The relevant excerpt of the scenario containing the table
    table_str = """
|2017|$ 307403|
|2018|$ 828084|
|2019|$ 724899|
|2020|$ 795000|
|2021|$ 1674548|
"""

    year_amount = parse_table(table_str)

    # As per the financial statement, these amounts are as of Dec 31, 2016.
    # Therefore, the "next three years" are 2017, 2018, and 2019.
    start_year = 2017
    total_next_three = compute_next_three_years_total(year_amount, start_year)

    with open(args.output, 'w') as f_out:
        # The question asks for the total in thousands, so we keep the unit.
        f_out.write(str(total_next_three))

if __name__ == '__main__':
    main()
