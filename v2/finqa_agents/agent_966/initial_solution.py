import argparse
import re

SCENARIO_TABLE = """
|( in millions )|years ended december 31 , 2013|years ended december 31 , 2012|years ended december 31 , 2011|years ended december 31 , 2010|years ended december 31 , 2009|
|-|-|-|-|-|-|
|net income ( loss )|$ 132.8|$ 119.0|$ 17.1|$ -29.2 ( 29.2 )|$ -373.4 ( 373.4 )|
|depreciation and amortization|208.2|210.2|204.9|209.4|218.2|
|income tax expense ( benefit )|62.7|67.1|11.2|-7.8 ( 7.8 )|-87.8 ( 87.8 )|
|interest expense net|250.1|307.4|324.2|391.9|431.7|
|ebitda|653.8|703.7|557.4|564.3|188.7|
|non-cash equity-based compensation|8.6|22.1|19.5|11.5|15.9|
|sponsor fees|2.5|5.0|5.0|5.0|5.0|
|consulting and debt-related professional fees|0.1|0.6|5.1|15.1|14.1|
|goodwill impairment|2014|2014|2014|2014|241.8|
|net loss ( gain ) on extinguishments of long-term debt|64.0|17.2|118.9|-2.0 ( 2.0 )|2014|
|litigation net ( i )|-4.1 ( 4.1 )|4.3|2014|2014|2014|
|ipo- and secondary-offering related expenses|75.0|2014|2014|2014|2014|
|other adjustments ( ii )|8.6|13.7|11.4|7.9|-0.1 ( 0.1 )|
|adjusted ebitda|$ 808.5|$ 766.6|$ 717.3|$ 601.8|$ 465.4|
"""


def extract_first_numeric(cell: str) -> float:
    """Extract the first occurring numeric value (including possible sign and decimal) from a table cell."""
    # Remove commas for thousands separators
    cell = cell.replace(',', '')
    # Regex to capture something like -29.2, 132.8, 62, 241.8 etc
    match = re.search(r"-?\d+\.\d+|-?\d+", cell)
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(match.group())


def parse_table(table_text: str):
    """Return a dict mapping row label -> first numeric value for 2013 column."""
    rows = {}
    for line in table_text.splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('|-'):
            continue  # skip header separator
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        label = parts[0].lower()
        value_2013 = parts[1]
        rows[label] = extract_first_numeric(value_2013)
    return rows


def compute_effective_tax_rate(net_income: float, tax_expense: float) -> float:
    """Effective tax rate defined as tax_expense / (net_income + tax_expense)"""
    pre_tax_income = net_income + tax_expense
    if pre_tax_income == 0:
        raise ValueError("Pre-tax income is zero, cannot compute effective tax rate.")
    return tax_expense / pre_tax_income


def main():
    parser = argparse.ArgumentParser(description="Compute effective tax rate for 2013.")
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TABLE)

    # Retrieve required figures (case-insensitive keys)
    net_income = rows.get('net income ( loss )')
    tax_expense = rows.get('income tax expense ( benefit )')

    if net_income is None or tax_expense is None:
        raise KeyError("Required data not found in table.")

    rate = compute_effective_tax_rate(net_income, tax_expense) * 100  # convert to percentage
    # Round to one decimal place as in provided answer (32.1%)
    answer = f"{rate:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
