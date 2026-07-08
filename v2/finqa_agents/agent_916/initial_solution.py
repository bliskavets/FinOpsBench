import argparse, re, json, sys, os

def parse_table(table_str):
    """Parses a markdown style table and returns a dict of {row_name: {year: value}}"""
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # remove header separator lines starting with |- or ||
    # First find the header line to get years
    header_line = None
    for i, l in enumerate(lines):
        if l.startswith("||") and "|" in l[2:]:
            header_line = l
            header_idx = i
            break
    if header_line is None:
        raise ValueError("Header line not found in table")
    # Extract year titles
    header_parts = [p.strip() for p in header_line.strip('|').split('|') if p.strip()]
    # header_parts now like ['2012', '2011'] (assuming first column blank)
    # The first cell might be empty (row index). Let's ensure.
    if not header_parts[0]:
        header_parts = header_parts[1:]
    years = header_parts
    # Skip separator line next
    idx = header_idx + 2  # skip header and separator

    data = {}
    for l in lines[idx:]:
        if l.startswith("----"):
            break
        if not l.startswith("|"):
            continue
        parts = [p.strip() for p in l.strip('|').split('|')]
        if len(parts) < len(years) + 1:
            continue  # malformed
        row_name = parts[0].lower()
        row_values = {}
        for y_idx, year in enumerate(years):
            val_raw = parts[y_idx + 1]
            # remove percentage signs and parenthetical duplicates, commas etc.
            val_clean = re.sub(r'[()%]', '', val_raw).strip()
            if val_clean.endswith('%'):
                val_clean = val_clean[:-1]
            try:
                val = float(val_clean)
            except ValueError:
                # skip if can't convert
                continue
            row_values[year] = val
        data[row_name] = row_values
    return data

def compute_percentage_increase(old, new):
    return ((new - old) / old) * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_str = """
    ||2012|2011|
    |-| -|-|
    |statutory rate applied to income from continuing operations before income taxes|35% ( 35 % )|35% ( 35 % )|
    |effects of foreign operations including foreign tax credits|18|6|
    |change in permanent reinvestment assertion|2014|5|
    |adjustments to valuation allowances|21|14|
    |tax law changes|2014|1|
    |effective income tax rate on continuing operations|74% ( 74 % )|61% ( 61 % )|
    """
    data = parse_table(table_str)
    key = 'adjustments to valuation allowances'
    row = data.get(key)
    if row is None or '2011' not in row or '2012' not in row:
        raise ValueError("Required data not found")
    old_val = row['2011']
    new_val = row['2012']
    pct_inc = compute_percentage_increase(old_val, new_val)
    # Round to integer if whole number
    if pct_inc.is_integer():
        answer = f"{int(pct_inc)}%"
    else:
        answer = f"{pct_inc:.2f}%"
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
