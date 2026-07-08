import argparse
import re

def extract_numbers_from_table(table_str):
    """Parse the markdown like table and return the row that starts with the
    'proved undeveloped reserves as of december 31 2010' label. Returns a tuple
    (us_onshore, north_america) as floats.
    """
    target_row_prefix = 'proved undeveloped reserves as of december 31 2010'
    for raw_line in table_str.splitlines():
        line = raw_line.strip().lower()
        if not line.startswith('|'):
            continue  # skip header / irrelevant lines
        # Remove leading and trailing '|', then split
        # Keep original raw line for value extraction (not lower-cased)
        if target_row_prefix in line:
            # Use the original raw_line to capture exact numbers
            parts = [p.strip() for p in raw_line.strip().strip('|').split('|')]
            # Expected order: label | u.s onshore | canada | north america
            try:
                us_onshore_str = parts[1]  # index 1 after removing leading ''
                canada_str = parts[2]
                north_america_str = parts[3]
            except IndexError:
                raise ValueError('Unexpected table format.')

            def _to_number(s):
                # Remove anything that is not a digit or minus sign or dot
                cleaned = re.sub(r'[^0-9.-]', '', s)
                if cleaned == '':
                    raise ValueError(f'Cannot parse number from {s!r}')
                return float(cleaned)

            us_onshore = _to_number(us_onshore_str)
            north_america = _to_number(north_america_str)
            return us_onshore, north_america
    raise ValueError('Target row not found in table.')


def compute_percentage(us_onshore, north_america):
    if north_america == 0:
        raise ZeroDivisionError('North America total reserves cannot be zero.')
    return (us_onshore / north_america) * 100


def format_percentage(value, decimals=1):
    return f"{value:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser(description='Compute percentage of proved undeveloped reserves for US onshore.')
    parser.add_argument('--output', required=True, help='Path to write the final answer.')
    args = parser.parse_args()

    # The table extracted from the scenario description (kept verbatim except indentation)
    table_markdown = """
||u.s . onshore|canada|north america|
|-|-|-|-|
|proved undeveloped reserves as of december 31 2010|411|420|831|
|extensions and discoveries|118|30|148|
|revisions due to prices|-2 ( 2 )|-14 ( 14 )|-16 ( 16 )|
|revisions other than price|-56 ( 56 )|5|-51 ( 51 )|
|conversion to proved developed reserves|-68 ( 68 )|-62 ( 62 )|-130 ( 130 )|
|proved undeveloped reserves as of december 31 2011|403|379|782|
"""

    us_onshore, north_america = extract_numbers_from_table(table_markdown)
    percent_value = compute_percentage(us_onshore, north_america)
    answer = format_percentage(percent_value, 1)

    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()