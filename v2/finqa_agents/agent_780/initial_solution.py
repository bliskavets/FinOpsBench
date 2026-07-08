import argparse
import re


def parse_interest_values(table_str):
    """Parse the interest net of capitalized interest values for each year from the markdown table.

    Returns a dict {year:int, value: float}
    """
    # extract header years
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    header_line = lines[0]
    # header like '||2016|2015|2014|'
    header_years = [int(y) for y in re.findall(r'\d{4}', header_line)]

    # find the line that contains interest net of capitalized interest
    interest_line = None
    for ln in lines:
        if ln.lower().startswith('|interest net of capitalized interest'):
            interest_line = ln
            break
    if not interest_line:
        raise ValueError("Interest line not found in the table")

    # split by '|', ignore the first empty and descriptor column
    cols = [c.strip() for c in interest_line.split('|') if c.strip()]
    # first column is the descriptor, following columns correspond to header_years order
    descriptor = cols[0].lower()
    assert 'interest net of capitalized interest' in descriptor
    amounts = cols[1:]

    if len(amounts) != len(header_years):
        raise ValueError("Mismatch between header years and amount columns")

    values = {}
    for year, amt_str in zip(header_years, amounts):
        # remove dollar sign, commas, spaces, parentheses, etc.
        amt_clean = amt_str.replace('$', '').replace(',', '').strip()
        # Some values like '$ -39293 ( 39293 )' contain extra description – take the first number sequence
        match = re.search(r'-?\d+', amt_clean)
        if not match:
            raise ValueError(f"Could not parse amount for year {year}: {amt_str}")
        values[year] = int(match.group())
    return values


def compute_percentage_increase(val_start, val_end):
    """Return percentage increase from val_start to val_end as float (0-100)."""
    if val_start == 0:
        raise ZeroDivisionError("Initial value is zero; cannot compute percentage increase")
    return (val_end - val_start) / val_start * 100


def main():
    parser = argparse.ArgumentParser(description="Compute interest increase between 2015 and 2016.")
    parser.add_argument('--output', required=True, help='Path to output file for the answer')
    args = parser.parse_args()

    # The relevant markdown-formatted table from the scenario description
    table_md = """
||2016|2015|2014|
|-|-|-|-|
|interest net of capitalized interest|$ 252030|$ 222088|$ 197383|
|income taxes net of refunds received|$ -39293 ( 39293 )|$ 41108|$ 342741|
"""

    values = parse_interest_values(table_md)
    # We need the increase observed during 2015 and 2016 -> between those two years
    start_year = 2015
    end_year = 2016

    percent_inc = compute_percentage_increase(values[start_year], values[end_year])
    # Round to one decimal place as in correct answer format (13.5%)
    answer = f"{percent_inc:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
