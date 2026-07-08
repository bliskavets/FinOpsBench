import argparse, sys, textwrap, re, json, math

def parse_table(table_str):
    """Parse markdown table, return list of dicts."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # remove separator line starting with |-|-.
    header_line = None
    data_lines = []
    for ln in lines:
        if ln.startswith('|') and ln.endswith('|'):
            if header_line is None:
                header_line = ln
            elif ln.startswith('|-') and ln.endswith('|'):
                # separator row after header, skip
                continue
            else:
                data_lines.append(ln)
    if header_line is None:
        raise ValueError('Header not found in table')
    headers = [h.strip().lower() for h in header_line.strip('|').split('|')]
    records = []
    for ln in data_lines:
        cols = [c.strip() for c in ln.strip('|').split('|')]
        if len(cols) != len(headers):
            # handle malformed row
            continue
        rec = {h: c for h, c in zip(headers, cols)}
        records.append(rec)
    return records

def extract_number(text):
    """Extract first number (int) occurring in text (handles commas)."""
    m = re.search(r"(-?\d[\d,]*)", text)
    if not m:
        raise ValueError(f'No number found in {text}')
    return int(m.group(1).replace(',', ''))

def compute_percentage(records, target_project):
    total_mw = 0
    target_mw = 0
    for rec in records:
        mw = extract_number(rec['gross mw'])
        total_mw += mw
        if rec['project'].strip().lower() == target_project.lower():
            target_mw = mw
    if total_mw == 0:
        raise ZeroDivisionError('Total MW is zero')
    pct = target_mw / total_mw * 100
    # round to nearest whole number as in the document
    pct_rounded = round(pct)
    return pct_rounded

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    scenario_table = textwrap.dedent("""
    |project|location|fuel|gross mw|aes equity interest ( percent rounded )|
    |-|-|-|-|-|
    |ballylumford|united kingdom|gas|1246|100% ( 100 % )|
    |jhrh ( 1 )|china|hydro|379|35% ( 35 % )|
    |nueva ventanas|chile|coal|272|71% ( 71 % )|
    |st . nikola|bulgaria|wind|156|89% ( 89 % )|
    |guacolda 4 ( 2 )|chile|coal|152|35% ( 35 % )|
    |dong qi ( 3 )|china|wind|49|49% ( 49 % )|
    |huanghua ii ( 3 )|china|wind|49|49% ( 49 % )|
    |st . patrick|france|wind|35|100% ( 100 % )|
    |north rhins|scotland|wind|22|100% ( 100 % )|
    |kepezkaya|turkey|hydro|28|51% ( 51 % )|
    |damlapinar ( 4 )|turkey|hydro|16|51% ( 51 % )|
    """)

    records = parse_table(scenario_table)
    pct_answer = compute_percentage(records, 'nueva ventanas')
    answer_str = f"{pct_answer}%"

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer_str)

if __name__ == '__main__':
    main()
