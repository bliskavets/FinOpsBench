import argparse
import re

# Scenario description and table as given
scenario_table = """
|date|pmi|pmi compensation survey group ( 12 )|s&p 500 index|
|-|-|-|-|
|december 31 2010|$ 100.00|$ 100.00|$ 100.00|
|december 31 2011|$ 139.80|$ 114.10|$ 102.10|
|december 31 2012|$ 154.60|$ 128.00|$ 118.50|
|december 31 2013|$ 167.70|$ 163.60|$ 156.80|
|december 31 2014|$ 164.20|$ 170.10|$ 178.30|
|december 31 2015|$ 186.20|$ 179.20|$ 180.80|
"""

def parse_table(table_str):
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # skip non-row lines (like separator of dashes)
        # remove leading and trailing '|'
        if line.count('|') < 2:
            continue
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        # skip separator row of hyphens
        if all(re.fullmatch(r'-+', c) for c in cells):
            continue
        rows.append(cells)
    # First row is header
    header = rows[0]
    data_rows = rows[1:]
    return header, data_rows

def extract_value(value_str):
    """Convert something like '$ 186.20' to float 186.20"""
    # remove $ and commas and spaces
    cleaned = value_str.replace('$', '').replace(',', '').strip()
    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"Could not convert value: {value_str}")

def calculate_difference():
    header, data_rows = parse_table(scenario_table)
    # Determine columns indices
    try:
        pmi_idx = header.index('pmi')
        sp500_idx = header.index('s&p 500 index')
    except ValueError as e:
        raise RuntimeError("Required columns not found in table header") from e

    # Extract baseline (2010) and final (2015) rows
    baseline_row = None
    final_row = None
    for row in data_rows:
        date = row[0].lower()
        if '2010' in date:
            baseline_row = row
        elif '2015' in date:
            final_row = row
    if baseline_row is None or final_row is None:
        raise RuntimeError("Baseline or final row not found in table data")

    baseline_pmi = extract_value(baseline_row[pmi_idx])
    baseline_sp = extract_value(baseline_row[sp500_idx])
    final_pmi = extract_value(final_row[pmi_idx])
    final_sp = extract_value(final_row[sp500_idx])

    # Calculate cumulative return percentages
    pmi_return_pct = (final_pmi - baseline_pmi) / baseline_pmi * 100
    sp_return_pct = (final_sp - baseline_sp) / baseline_sp * 100

    diff_pct = pmi_return_pct - sp_return_pct
    # Round to two decimals
    return f"{diff_pct:.2f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path to write the answer')
    args = parser.parse_args()

    answer = calculate_difference()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()