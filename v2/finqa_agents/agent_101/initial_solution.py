import argparse, re, sys, textwrap, json

def extract_table_block(text):
    """Return the lines belonging to the markdown table."""
    lines = text.splitlines()
    table_lines = []
    in_table = False
    for ln in lines:
        if ln.strip().startswith('----') and not in_table:
            # first delimiter
            in_table = True
            continue
        if in_table:
            if ln.strip().startswith('----'):
                break
            table_lines.append(ln)
    return table_lines


def parse_table(table_lines):
    """Parse markdown table lines into list of rows (list of cells)"""
    rows = []
    for ln in table_lines:
        ln_stripped = ln.strip()
        if not ln_stripped.startswith('|'):
            continue
        # split by '|', remove first and last empty parts if present
        parts = [p.strip() for p in ln_stripped.split('|')]
        if parts and parts[0] == '':
            parts = parts[1:]
        if parts and parts[-1] == '':
            parts = parts[:-1]
        rows.append(parts)
    return rows


def clean_number(value_str):
    """Convert a table cell like '$ 14953' or '11.4% ( 11.4 % )' to float.
    We only need plain numbers here.
    """
    # keep digits and dot only
    num = re.sub(r'[^0-9.\-]', '', value_str)
    if num == '':
        raise ValueError(f"Cannot clean number from '{value_str}'")
    return float(num)


def compute_growth(table_rows):
    # header row contains years
    header = None
    for row in table_rows:
        if row and re.fullmatch(r'20\d{2}', row[0]):
            # actually header row has empty first cell, but safer
            continue
    header = table_rows[0]  # after parsing, first row is ['', '2012','2011','2010'] maybe
    # Guarantee mapping year->index (skip first cell)
    year_indices = {}
    for idx, cell in enumerate(header[1:], start=1):
        year_indices[cell] = idx
    # find operating profit row
    op_row = None
    for row in table_rows:
        if row and row[0].lower().startswith('operating profit'):
            op_row = row
            break
    if not op_row:
        raise RuntimeError('Operating profit row not found')
    # extract numbers
    v2011 = clean_number(op_row[year_indices['2011']])
    v2010 = clean_number(op_row[year_indices['2010']])
    growth = (v2011 - v2010) / v2010 * 100
    # round to one decimal
    return round(growth, 1)


def main():
    scenario_text = textwrap.dedent("""
    aeronautics business segment 2019s results of operations discussion .
    the increase in our consolidated net adjustments for 2011 as compared to 2010 primarily was due to an increase in profit booking rate adjustments at our is&gs and aeronautics business segments .
    aeronautics our aeronautics business segment is engaged in the research , design , development , manufacture , integration , sustainment , support , and upgrade of advanced military aircraft , including combat and air mobility aircraft , unmanned air vehicles , and related technologies .
    aeronautics 2019 major programs include the f-35 lightning ii joint strike fighter , f-22 raptor , f-16 fighting falcon , c-130 hercules , and the c-5m super galaxy .
    aeronautics 2019 operating results included the following ( in millions ) : .

    ----
    Table:

    ||2012|2011|2010|
    |-|-|-|-|
    |net sales|$ 14953|$ 14362|$ 13109|
    |operating profit|1699|1630|1498|
    |operating margins|11.4% ( 11.4 % )|11.3% ( 11.3 % )|11.4% ( 11.4 % )|
    |backlog at year-end|30100|30500|27500|
    ----
    """)

    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='output file path')
    args = parser.parse_args()

    table_lines = extract_table_block(scenario_text)
    table_rows = parse_table(table_lines)
    growth = compute_growth(table_rows)
    answer = f"{growth}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
