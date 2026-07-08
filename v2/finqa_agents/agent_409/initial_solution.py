import argparse
import re

# Scenario description and table are embedded as multiline strings
SCENARIO_TABLE = """
|( in millions )|december 312014|net inflows ( outflows )|acquisition ( 1 )|market change|fx impact|december 312015|
|-|-|-|-|-|-|-|
|asset allocation and balanced|$ 183032|$ 12926|$ 2014|$ -6731 ( 6731 )|$ -3391 ( 3391 )|$ 185836|
|target date/risk|128611|218|2014|-1308 ( 1308 )|-1857 ( 1857 )|125664|
|fiduciary|66194|3985|2014|627|-6373 ( 6373 )|64433|
|futureadvisor|2014|38|366|-1 ( 1 )|2014|403|
|multi-asset|$ 377837|$ 17167|$ 366|$ -7413 ( 7413 )|$ -11621 ( 11621 )|$ 376336|
"""

def extract_number(cell: str) -> int:
    """Extract the first signed integer found in a table cell."""
    # Remove $ and commas
    cleaned = cell.replace("$", "").replace(",", "")
    # Find first occurrence of + or - followed by digits OR just digits
    match = re.search(r"[-+]?[0-9]+", cleaned)
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return int(match.group())

def compute_effect(table_text: str, row_name: str) -> int:
    """Compute absolute combined effect of market change and fx impact for a given row."""
    lines = [ln.strip() for ln in table_text.splitlines() if ln.strip().startswith('|')]
    header = lines[0].split('|')[1:-1]
    # find indices of relevant columns
    market_idx = header.index('market change')
    fx_idx = header.index('fx impact')

    for line in lines[2:]:  # skip header and separator
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if parts[0].lower() == row_name.lower():
            market_val = extract_number(parts[market_idx])
            fx_val = extract_number(parts[fx_idx])
            return abs(market_val + fx_val)
    raise ValueError(f"Row '{row_name}' not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    result = compute_effect(SCENARIO_TABLE, 'asset allocation and balanced')

    # Write the result as a plain string
    with open(args.output, 'w') as f:
        f.write(str(result))

if __name__ == '__main__':
    main()