import argparse
import re

# Raw table string copied from scenario for parsing
TABLE_STR = """
|alumina production ( kmt )|15720|16606|16618|
|third-party alumina shipments ( kmt )|10755|10652|9966|
|alcoa 2019s average realized price per metric ton of alumina|$ 317|$ 324|$ 328|
|alcoa 2019s average cost per metric ton of alumina*|$ 237|$ 282|$ 295|
|third-party sales|$ 3455|$ 3509|$ 3326|
|intersegment sales|1687|1941|2235|
|total sales|$ 5142|$ 5450|$ 5561|
|atoi|$ 746|$ 370|$ 259|
"""

# Years correspond to order: 2015 | 2014 | 2013 as per the original table header
YEARS = [2015, 2014, 2013]


def parse_table(table_str):
    """Parse the markdown-like table and return a dict: {row_name: {year: value}}"""
    data = {}
    for line in table_str.strip().splitlines():
        if not line.startswith('|'):
            continue
        # split removing first and last '|' then split by '|'
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) != 4:
            continue  # malformed row, skip
        row_name, *values = parts
        row_dict = {}
        for year, raw_val in zip(YEARS, values):
            # remove dollar sign, commas, spaces
            cleaned = re.sub(r'[^0-9.\-]', '', raw_val)
            if cleaned == '':
                continue
            row_dict[year] = float(cleaned)
        data[row_name.lower()] = row_dict
    return data


def compute_percentual_reduction(data):
    """Compute the percentual reduction of intersegment sales relative to total sales between 2013 and 2014."""
    intersegment_2013 = data['intersegment sales'][2013]
    intersegment_2014 = data['intersegment sales'][2014]

    total_2013 = data['total sales'][2013]
    total_2014 = data['total sales'][2014]

    pct_2013 = intersegment_2013 / total_2013 * 100
    pct_2014 = intersegment_2014 / total_2014 * 100

    reduction = pct_2013 - pct_2014
    # round to two decimals as in the expected answer 4.58%
    return round(reduction, 2)


def main(output_path):
    data = parse_table(TABLE_STR)
    reduction = compute_percentual_reduction(data)
    with open(output_path, 'w') as f:
        f.write(f"{reduction}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)