import argparse
import re


def parse_table(table_str):
    """Parse markdown table into dict of row -> list of yearly values"""
    rows = {}
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # skip header lines (first two)
    content_lines = [ln for ln in lines if ln.startswith('|')]
    if len(content_lines) < 3:
        raise ValueError("Table content seems too short to parse.")

    header_line = content_lines[0]
    year_headers = [h.strip() for h in header_line.split('|')[2:-1]] + [header_line.split('|')[-1].strip()]
    # Actually headers include an empty first due to leading '|'. We'll parse correctly by enumerating.

    for ln in content_lines[2:]:  # skip header and separator
        parts = [p.strip() for p in ln.split('|')][1:-1]  # drop leading and trailing empty
        if not parts:
            continue
        row_name = parts[0].lower()
        # convert value strings to float
        values = []
        for val_str in parts[1:]:
            # Remove $ , spaces
            clean = re.sub(r'[^0-9.\-]', '', val_str)
            if clean == '':
                values.append(None)
            else:
                values.append(float(clean))
        rows[row_name] = values
    return rows, year_headers


def main(output_path):
    table_str = """
    |december 31 ( in dollars )|2013|2014|2015|2016|2017|2018|
    |-|-|-|-|-|-|-|
    |jpmorgan chase|$ 100.00|$ 109.88|$ 119.07|$ 160.23|$ 203.07|$ 189.57|
    |kbw bank index|100.00|109.36|109.90|141.23|167.49|137.82|
    |s&p financial index|100.00|115.18|113.38|139.17|169.98|147.82|
    |s&p 500 index|100.00|113.68|115.24|129.02|157.17|150.27|
    """
    rows, year_headers = parse_table(table_str)

    # We need the 2018 values which is the last entry
    try:
        jpm_2018 = rows['jpmorgan chase'][-1]
        kbw_2018 = rows['kbw bank index'][-1]
    except KeyError as e:
        raise ValueError(f"Missing expected row in table: {e}")

    answer = 'yes' if jpm_2018 > kbw_2018 else 'no'

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initial solution for JPM vs KBW performance question.')
    parser.add_argument('--output', type=str, required=True, help='Path to output file')
    args = parser.parse_args()

    main(args.output)