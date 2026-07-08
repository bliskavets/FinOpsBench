import argparse
import re

def parse_table(table_str):
    """Parse markdown style table into list of dict rows."""
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # find header and separator
    header_line_idx = None
    sep_idx = None
    for i, ln in enumerate(lines):
        if '|' in ln and '-' not in ln:
            header_line_idx = i
            # next line should be separator starting with |-
            if i + 1 < len(lines) and set(lines[i+1].replace('|', '').strip()) <= {'-'}:
                sep_idx = i + 1
            else:
                # sometimes header separated by --- same line; but we expect the markdown style with separate separator
                pass
            break
    if header_line_idx is None or sep_idx is None:
        raise ValueError('Could not locate table header in provided string')

    headers = [h.strip().lower() for h in lines[header_line_idx].strip('|').split('|')]
    data_lines = lines[sep_idx+1:]
    rows = []
    for ln in data_lines:
        if not ln.startswith('|'):
            # reached end of table
            break
        cols = [c.strip() for c in ln.strip('|').split('|')]
        if len(cols) != len(headers):
            continue  # skip malformed rows
        row = {headers[i]: cols[i] for i in range(len(headers))}
        rows.append(row)
    return rows


def compute_percent_owned(rows):
    total_owned = None
    total_facilities = None
    for row in rows:
        if row['segment'].lower() == 'total':
            # columns names: number of facilities owned, number of facilities total
            total_owned = int(row['number of facilities owned'])
            total_facilities = int(row['number of facilities total'])
            break
    if total_owned is None or total_facilities is None:
        # compute by summation if no explicit total row
        total_owned = sum(int(r['number of facilities owned']) for r in rows)
        total_facilities = sum(int(r['number of facilities total']) for r in rows)
    percent = total_owned / total_facilities * 100
    return round(percent, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()

    # Embedded scenario text containing the markdown table.
    scenario_text = """
    |segment|number of facilities owned|number of facilities leased|number of facilities total|
    |-|-|-|-|
    |corrugated packaging|112|61|173|
    |consumer packaging|84|55|139|
    |corporate and significant regional offices|2014|10|10|
    |total|196|126|322|
    """

    rows = parse_table(scenario_text)
    percent_owned = compute_percent_owned(rows)
    answer = f"{percent_owned:.2f}%"

    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()