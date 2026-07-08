import argparse
import re

def parse_table(table_str):
    """Very lightweight parser for the specific markdown-style table used in the scenario.
    Returns a dict whose keys are the row names (lower-cased) and the values are dicts
    mapping column headers to the numeric value found (as float, in millions).
    """
    # Split header lines and data lines.
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]

    # First non separator line is header
    header_line = None
    for ln in lines:
        if not ln.startswith('|-'):
            header_line = ln
            break
    if header_line is None:
        raise ValueError("Header not found")

    headers = [h.strip().lower() for h in header_line.split('|')[1:-1]]  # ignore outer pipes

    # Build rows
    data = {}
    for ln in lines[lines.index(header_line) + 2:]:  # skip header and separator
        if ln.startswith('|-'):
            continue
        cells = [c.strip() for c in ln.split('|')[1:-1]]
        if len(cells) != len(headers):
            continue  # skip malformed rows
        row_name = cells[0].lower()
        values = {}
        for hdr, cell in zip(headers[1:], cells[1:]):  # headers[0] is the row heading ("in millions")
            # Extract numeric value (remove $ and commas and explanatory parentheses)
            number_search = re.search(r'([\-]?[0-9,.]+)', cell)
            if number_search:
                num = float(number_search.group(1).replace(',', ''))
                values[hdr] = num
        data[row_name] = values
    return data


def compute_percent_residential_2011(table_data):
    # Row we need is 'december 31'
    row = table_data.get('december 31')
    if row is None:
        raise ValueError("December 31 row not found")

    # The columns we care: '2011 residential mortgages ( a )' and '2011 total'
    res_key = '2011 residential mortgages ( a )'
    total_key = '2011 total'

    res_value = row[res_key]
    total_value = row[total_key]

    percent = round(res_value / total_value * 100)
    return f"{int(percent)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # Hard-coded table string extracted from the scenario description (without the explanatory footnotes)
    table_str = """
    |in millions|2011 residential mortgages ( a )|2011 home equity loans/lines ( b )|2011 total|2011 residential mortgages ( a )|2011 home equity loans/lines ( b )|total|
    |-|-|-|-|-|-|-|
    |january 1|$ 144|$ 150|$ 294|$ 229|$ 41|$ 270|
    |reserve adjustments net|102|4|106|120|144|264|
    |losses 2013 loan repurchases and settlements|-163 ( 163 )|-107 ( 107 )|-270 ( 270 )|-205 ( 205 )|-35 ( 35 )|-240 ( 240 )|
    |december 31|$ 83|$ 47|$ 130|$ 144|$ 150|$ 294|
    """

    table_data = parse_table(table_str)
    answer = compute_percent_residential_2011(table_data)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()