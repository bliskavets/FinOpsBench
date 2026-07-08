import argparse
import re

def parse_table(table_str):
    lines = [line.strip() for line in table_str.strip().split('\n') if line.strip()]
    header = lines[0].split('|')[1:-1]  # ignore the empty strings from leading/trailing |
    records = []
    for line in lines[1:]:
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if len(parts) != len(header):
            continue  # skip malformed lines
        record = dict(zip(header, parts))
        records.append(record)
    return records


def extract_number(value_str):
    """Convert a string like '$ 1,234' or '1234' to an int."""
    cleaned = re.sub(r'[^0-9]', '', value_str)
    return int(cleaned)


def compute_percentage(records, segment_name):
    segment_2005 = None
    total_2005 = None
    for rec in records:
        name = rec['reporting segment'].lower()
        if name == segment_name.lower():
            segment_2005 = extract_number(rec['fiscal 2005 net sales'])
        if name == 'total':
            total_2005 = extract_number(rec['fiscal 2005 net sales'])
    if segment_2005 is None or total_2005 is None or total_2005 == 0:
        raise ValueError('Required data not found in table')
    percentage = round(segment_2005 / total_2005 * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()

    # The table extracted from the scenario description.
    table_str = """
|reporting segment|fiscal 2006 net sales|fiscal 2005 net sales|% (  % ) increase/ ( decrease )|
|consumer foods|$ 6504|$ 6598|( 1 ) % (  % )|
|food and ingredients|3189|2986|7% ( 7 % )|
|trading and merchandising|1186|1224|( 3 ) % (  % )|
|international foods|603|576|5% ( 5 % )|
|total|$ 11482|$ 11384|1% ( 1 % )|
"""

    records = parse_table(table_str)
    answer = compute_percentage(records, 'food and ingredients')

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
