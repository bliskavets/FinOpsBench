import argparse
import re

def parse_table(table_str):
    """Parse markdown like table into dict of category -> years (int)."""
    # Split lines, ignore header and separator lines
    lines = [l.strip() for l in table_str.strip().split('\n') if l.strip()]
    # remove first two lines (header delimiter and header row) maybe pattern
    content_lines = []
    for ln in lines:
        if ln.startswith('|') and not set(ln) <= {'|', '-', ' '}:
            content_lines.append(ln)
    # content_lines include header and rows
    if not content_lines:
        return {}
    # first line is header, skip
    rows = content_lines[1:]
    result = {}
    for row in rows:
        # split by '|' and strip
        parts = [p.strip() for p in row.split('|') if p.strip()]
        if len(parts) >= 2:
            category, years_str = parts[0].lower(), parts[1]
            # extract integer from years_str
            match = re.search(r"\d+", years_str)
            if match:
                result[category] = int(match.group())
    return result

def main(output_path):
    # Table as provided in scenario description
    table = """
    ||weighted averageuseful life ( years )|
    |-|-|
    |purchased technology|6|
    |customer contracts and relationships|10|
    |trademarks|8|
    |acquired rights to use technology|8|
    |localization|1|
    |other intangibles|3|
    """
    data = parse_table(table)
    purchased = data.get('purchased technology')
    customer_contracts = data.get('customer contracts and relationships')

    if purchased is None or customer_contracts is None:
        raise ValueError("Necessary categories not found in table parsing")

    answer = 'yes' if purchased > customer_contracts else 'no'

    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
