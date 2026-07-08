import argparse, re, json, textwrap, sys

def parse_value(cell: str) -> float:
    """Extract the first float number from the cell text."""
    match = re.search(r'-?\d+\.\d+', cell.replace(',', ''))
    if match:
        return float(match.group())
    # Occasionally a cell may contain an integer without decimal point
    match_int = re.search(r'-?\d+', cell.replace(',', ''))
    if match_int:
        return float(match_int.group())
    raise ValueError(f"No numeric value found in cell: {cell}")


def build_table_dict(table_str: str):
    rows = {}
    for line in table_str.strip().splitlines():
        line = line.strip()
        # ignore header separators
        if not line.startswith('|'):
            continue
        if set(line.strip('|').strip()) <= {'-', ''}:
            continue  # separator row
        # split respecting empty cells
        parts = [p.strip() for p in line.split('|')[1:-1]]  # drop leading and trailing '' from split
        if not parts:
            continue
        row_name = parts[0].lower()
        rows[row_name] = parts[1:4]  # the three year values
    return rows


def compute_percentage(inv_value: float, total_value: float) -> float:
    return round(inv_value / total_value * 100, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Table extracted from the scenario description
    table_str = textwrap.dedent('''
    | |2016|2015|2014|
    |-|-|-|-|
    |additions to plant and equipment|$ 1055.8|$ 1265.6|$ 1362.7|
    |acquisitions less cash acquired|2014|34.5|2014|
    |investments in and advances to unconsolidated affiliates|2014|4.3|-2.0 ( 2.0 )|
    |capital expenditures on a gaap basis|$ 1055.8|$ 1304.4|$ 1360.7|
    |capital lease expenditures ( a )|27.2|95.6|202.4|
    |purchase of noncontrolling interests in a subsidiary ( a )|2014|278.4|.5|
    |capital expenditures on a non-gaap basis|$ 1083.0|$ 1678.4|$ 1563.6|
    ''')

    table_dict = build_table_dict(table_str)

    inv_affiliates_cell_2015 = table_dict['investments in and advances to unconsolidated affiliates'][1]
    capex_gaap_cell_2015 = table_dict['capital expenditures on a gaap basis'][1]

    inv_value = parse_value(inv_affiliates_cell_2015)
    capex_value = parse_value(capex_gaap_cell_2015)

    percentage = compute_percentage(inv_value, capex_value)

    answer = f"{percentage}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()