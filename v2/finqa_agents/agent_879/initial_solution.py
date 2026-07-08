import argparse, re, json, math, sys

def parse_table(table_str):
    rows = []
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # find delimiter line starting with |-
    data_started = False
    for ln in lines:
        if ln.startswith('|-'):
            data_started = True
            continue
        if not data_started or ln.startswith('|location'):
            continue
        # expect |col1|col2|
        if ln.startswith('|') and ln.endswith('|'):
            parts = [p.strip() for p in ln[1:-1].split('|')]
            if len(parts) >= 2:
                rows.append({'location': parts[0].lower(), 'doors': int(re.sub(r'[^0-9]', '', parts[1]))})
    return rows


def compute_percentage(rows, target_location):
    total_doors = None
    target_doors = None
    for r in rows:
        loc = r['location']
        if loc == 'total':
            total_doors = r['doors']
        if target_location.lower() in loc:
            target_doors = r['doors']
    if total_doors is None or target_doors is None:
        raise ValueError('Necessary data not found in table')
    percent = target_doors / total_doors * 100.0
    # round to nearest whole number as per financial reporting convention
    return f"{int(round(percent))}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The table extracted from scenario description
    table = """
    |location|number of doors|
    |-|-|
    |the americas ( a )|6459|
    |europe|4864|
    |asia ( b )|130|
    |total|11453|
    """

    rows = parse_table(table)
    answer = compute_percentage(rows, 'asia')

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
