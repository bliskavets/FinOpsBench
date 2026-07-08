import argparse, re, json, sys, math, textwrap

def parse_table(table_str):
    """Parse the markdown like table into list of dicts."""
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # Skip separator line with -|- pattern (second line)
    header_line = lines[0]
    separator_index = 1
    headers = [h.strip() for h in header_line.split('|') if h.strip()]
    rows = []
    for line in lines[separator_index+1:]:
        if line.startswith('----'):
            continue
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if not parts:
            continue
        row_dict = {headers[i]: parts[i] for i in range(min(len(headers), len(parts)))}
        rows.append(row_dict)
    return rows


def clean_money(value_str):
    """Turn a string like '$ 81.1' or '-22.6 ( 22.6 )' into float (signed)."""
    # Take the first number that appears which may have sign and decimal.
    m = re.search(r'[-]?\$?\s*([0-9]+(?:\.[0-9]+)?)', value_str)
    if not m:
        raise ValueError(f"Cannot parse money from '{value_str}'")
    num = float(m.group(1))
    # determine sign by presence of leading '-'
    if '-' in value_str.split(m.group(0))[0]:
        num = -num
    return num


def compute_percentage(table_str):
    rows = parse_table(table_str)
    target_row = None
    for row in rows:
        name = row.get('') or row.get('foreign currency translation')  # placeholder
        # Actually the component name is in first header (blank header). Let's fetch first header name
    # Determine first column header
    header_first = [h.strip() for h in table_str.strip().splitlines()[0].split('|') if h.strip()][0]
    for row in rows:
        comp_name = row[header_first].lower()
        if 'accumulated other comprehensive income' in comp_name:
            target_row = row
            break
    if not target_row:
        raise ValueError('Target row not found')
    oci_str = target_row['other comprehensive income ( loss )']
    balance_2007_str = target_row['balance at december 31 2007']
    oci = clean_money(oci_str)
    balance_2007 = clean_money(balance_2007_str)
    percent = (oci / balance_2007) * 100
    return round(percent, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_markdown = textwrap.dedent("""
    ||balance at december 31 2006|other comprehensive income ( loss )|balance at december 31 2007|
    |-|-|-|-|
    |foreign currency translation|$ 267.7|$ 101.1|$ 368.8|
    |foreign currency hedges|-22.6 ( 22.6 )|-22.8 ( 22.8 )|-45.4 ( 45.4 )|
    |unrealized gains ( losses ) on securities|-0.5 ( 0.5 )|-1.4 ( 1.4 )|-1.9 ( 1.9 )|
    |unrecognized prior service cost and unrecognized ( gain ) / loss in actuarial assumptions|-35.4 ( 35.4 )|4.2|-31.2 ( 31.2 )|
    |accumulated other comprehensive income|$ 209.2|$ 81.1|$ 290.3|
    """)

    percentage = compute_percentage(table_markdown)
    with open(args.output, 'w') as f:
        f.write(f"{percentage:.2f}%")

if __name__ == '__main__':
    main()
