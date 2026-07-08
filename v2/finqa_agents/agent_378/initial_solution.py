import argparse, re, sys, textwrap

def extract_numeric_percent(cell: str) -> float:
    """Given a cell such as '4.0% ( 4.0 % )', return the numeric value 4.0 as float."""
    # look for a pattern like 4.0 or 2.1 possibly with leading sign
    m = re.search(r"(-?\d+\.\d+|-?\d+)", cell)
    if not m:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(m.group(0))


def parse_table(table_markdown: str):
    """Parse the simple markdown table and return a dict: {row_name: {year:int: value(str)}}"""
    lines = [ln.strip() for ln in table_markdown.strip().splitlines() if ln.strip()]

    # find header row that starts with '||'
    header_idx = None
    for i, ln in enumerate(lines):
        if ln.startswith('||'):
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("Header row not found")

    years = [int(y) for y in lines[header_idx].split('|') if y and y.isdigit()]

    # rows start after a separator line (---)
    data_start = header_idx + 2  # assume next line is |-|-|-|-|
    table = {}
    for ln in lines[data_start:]:
        if not ln.startswith('|'):
            continue
        parts = [p.strip() for p in ln.split('|') if p != '']
        if len(parts) < len(years)+1:
            continue  # malformed line
        row_name = parts[0].lower()
        row_vals = {}
        for idx, yr in enumerate(years):
            row_vals[yr] = parts[idx+1]
        table[row_name] = row_vals
    return table


def main(output_path: str):
    # Raw markdown table embedded (excerpt from scenario)
    table_markdown = textwrap.dedent(
        """
        ||2015|2014|2013|
        |-|-|-|-|
        |weighted average coupon of long-term borrowings at period-end ( 1 )|4.0% ( 4.0 % )|4.2% ( 4.2 % )|4.4% ( 4.4 % )|
        |effective average borrowing rate for long-term borrowings after swaps at period-end ( 1 )|2.1% ( 2.1 % )|2.3% ( 2.3 % )|2.2% ( 2.2 % )|
        """
    )

    table = parse_table(table_markdown)

    coupon_cell = table['weighted average coupon of long-term borrowings at period-end ( 1 )'][2015]
    effective_cell = table['effective average borrowing rate for long-term borrowings after swaps at period-end ( 1 )'][2015]

    coupon = extract_numeric_percent(coupon_cell)
    effective = extract_numeric_percent(effective_cell)

    difference = coupon - effective
    answer = f"{difference:.1f}%"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute difference in effective borrowing rate due to swaps")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
