import argparse
import re


def extract_balances(table_text):
    """Parse the markdown style table to extract the balances at December 31 for 2017 and 2018."""
    # Split lines and find the row that starts with balance at december 31
    balance_row = None
    for line in table_text.splitlines():
        if line.lower().startswith('|balance at december 31'):
            balance_row = line
            break
    if balance_row is None:
        raise ValueError("Could not locate the balance row in the table text")

    # The row looks like: |balance at december 31|$ 463|$ 348|$ 352|
    # Remove leading and trailing '|', then split
    cells = [c.strip() for c in balance_row.strip('|').split('|')]

    # The first cell is the label, the next cells correspond to 2018, 2017, 2016 in that order (per header)
    if len(cells) < 4:
        raise ValueError("Unexpected number of columns in balance row")

    # Remove dollar signs, commas and spaces, convert to int
    def clean_number(s):
        return int(re.sub(r'[^0-9\-]', '', s))

    balances = {
        2018: clean_number(cells[1]),
        2017: clean_number(cells[2]),
        2016: clean_number(cells[3]),
    }
    return balances


def compute_percentage_change(balances, start_year, end_year):
    """Compute percentage change from start_year to end_year, rounded to nearest integer percent."""
    start_value = balances[start_year]
    end_value = balances[end_year]
    if start_value == 0:
        raise ZeroDivisionError("Start year balance is zero, cannot compute percentage change")
    change = (end_value - start_value) / start_value * 100
    # Round to nearest whole percent as in the provided answer
    return f"{int(round(change))}%"


SCENARIO_TABLE = """
||2018|2017|2016|
|-|-|-|-|
|balance at january 1|$ 348|$ 352|$ 364|
|additions for current year tax positions|2|2014|2|
|additions for tax positions of prior years|146|2|1|
|reductions for tax positions of prior years|( 26 )|( 5 )|( 1 )|
|settlements|2014|2014|( 13 )|
|lapse of statute of limitations|( 7 )|( 1 )|( 1 )|
|balance at december 31|$ 463|$ 348|$ 352|
"""


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change of unrecognized tax benefits at year end between 2017 and 2018.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    balances = extract_balances(SCENARIO_TABLE)
    answer = compute_percentage_change(balances, 2017, 2018)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()