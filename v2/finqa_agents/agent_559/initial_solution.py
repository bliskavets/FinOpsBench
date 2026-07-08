import argparse, re, json, sys, os

table_markdown = """
|( dollar amounts in millions )|yearended december 31 , 2010|yearended december 31 , 2009|yearended december 31 , 2008|
|-|-|-|-|
|non-operating income ( expense ) gaap basis|$ 23|$ -6 ( 6 )|$ -577 ( 577 )|
|less : net income ( loss ) attributable to nci|-13 ( 13 )|22|-155 ( 155 )|
|non-operating income ( expense ) ( 1 )|36|-28 ( 28 )|-422 ( 422 )|
|compensation expense related to ( appreciation ) /depreciation on deferred compensation plans|-11 ( 11 )|-18 ( 18 )|38|
|non-operating income ( expense ) less net income ( loss ) attributable to nci as adjusted|$ 25|$ -46 ( 46 )|$ -384 ( 384 )|
"""

def clean_numeric(cell: str):
    """Extract the first signed integer number from a cell."""
    # remove commas and dollar signs for easier regex
    cell_clean = cell.replace(',', '')
    match = re.search(r'[-]?\d+', cell_clean)
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return int(match.group(0))

def extract_values(markdown: str):
    lines = [ln.strip() for ln in markdown.strip().split('\n') if ln.strip()]
    # Find the row that begins with the desired metric
    target_row = None
    for ln in lines:
        if ln.lower().startswith('|non-operating income ( expense ) gaap basis'):
            target_row = ln
            break
    if target_row is None:
        raise ValueError("Target row not found in table.")
    # Split the markdown row by '|', ignoring the first empty and metric cell
    parts = [p.strip() for p in target_row.split('|')]
    # Expected structure: ['', 'non-operating...', 'value_2010', 'value_2009', 'value_2008', '']
    if len(parts) < 5:
        raise ValueError("Unexpected markdown row format.")
    value_2010 = clean_numeric(parts[2])
    value_2009 = clean_numeric(parts[3])
    return value_2009, value_2010

def compute_percent_change(old: int, new: int) -> float:
    # Percent change relative to old period. Use absolute value of denominator to avoid sign ambiguity.
    if old == 0:
        raise ZeroDivisionError("Old value is zero, percent change undefined.")
    return (new - old) / abs(old) * 100.0

def main(output_path: str):
    old_val, new_val = extract_values(table_markdown)
    pct_change = compute_percent_change(old_val, new_val)
    # Round to nearest whole percent per provided answer format.
    pct_change_rounded = round(pct_change)
    answer_str = f"{pct_change_rounded}%"
    # Write answer
    with open(output_path, 'w') as f:
        f.write(answer_str)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer string.')
    args = parser.parse_args()
    main(args.output)