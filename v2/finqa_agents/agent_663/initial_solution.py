import argparse
import re

def parse_millions(value: str) -> int:
    """Convert a value like '$ 124' or '124' to int (millions)."""
    # Remove $ , commas and spaces
    value = value.replace('$', '').replace(',', '').strip()
    # Sometimes there can be parentheses to indicate negatives, handle that
    if value.startswith('(') and value.endswith(')'):
        value = '-' + value[1:-1]
    return int(value)


def extract_rsus_values(table_text: str):
    """Parse the markdown table and return dict {year:int value}."""
    lines = [l.strip() for l in table_text.split('\n') if l.strip()]
    # find header line with years and the separator line
    header_line = None
    sep_index = None
    for idx, line in enumerate(lines):
        if line.lower().startswith('|years ended'):
            header_line = line
            sep_index = idx + 1  # next should be separator ----
            break
    if header_line is None:
        raise ValueError('Header line not found')

    # Get the year columns from header
    header_parts = [p.strip() for p in header_line.strip('|').split('|')]
    years = header_parts[1:]  # skip first label column

    # Find rsus row (after separator lines maybe one or more)
    rsus_line = None
    for line in lines[sep_index+1:]:
        # stop if line looks like separator header (-----) for next table or text
        if not line.startswith('|'):
            continue
        parts = [p.strip() for p in line.strip('|').split('|')]
        if parts and parts[0].lower().startswith('rsus'):
            rsus_line = parts
            break
    if rsus_line is None:
        raise ValueError('RSUs row not found')

    values = rsus_line[1:]
    # Map years to values after cleaning '$'
    rsu_dict = {int(yr): parse_millions(val) for yr, val in zip(years, values)}
    return rsu_dict


def compute_change(table_text: str, year_start: int, year_end: int) -> int:
    rsu_dict = extract_rsus_values(table_text)
    if year_start not in rsu_dict or year_end not in rsu_dict:
        raise KeyError('Years not found in RSU data')
    return rsu_dict[year_end] - rsu_dict[year_start]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Table text from scenario description (kept exactly as in prompt)
    table_text = """
|years ended december 31|2009|2008|2007|
|-|-|-|-|
|rsus|$ 124|$ 132|$ 109|
|performance plans|60|67|54|
|stock options|21|24|22|
|employee stock purchase plans|4|3|3|
|total stock-based compensation expense|209|226|188|
|tax benefit|68|82|64|
|stock-based compensation expense net of tax|$ 141|$ 144|$ 124|
"""

    change = compute_change(table_text, 2007, 2008)

    with open(args.output, 'w') as f:
        f.write(str(change))

if __name__ == '__main__':
    main()