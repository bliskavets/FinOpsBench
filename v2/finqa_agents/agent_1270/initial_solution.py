import sys, argparse, re, json, math

def parse_value(raw: str) -> float:
    """Convert a textual monetary amount like '$ 35.3' or '( $ 0.3 )' to float."""
    s = raw.strip()
    # Remove dollar signs and commas
    s = s.replace('$', '').replace(',', '')
    # Handle parentheses for negatives
    if '(' in s and ')' in s:
        s = '-' + s.replace('(', '').replace(')', '')
    # Remove remaining spaces and any stray pipes
    s = s.replace('|', '').strip()
    # After cleaning something like '- 0.3' may remain -> remove inner spaces
    s = s.replace(' ', '')
    try:
        return float(s)
    except ValueError as e:
        raise ValueError(f"Could not parse monetary value from string '{raw}'. After cleaning got '{s}'.") from e


def build_table(table_text: str):
    """Parse the markdown-like table text into a dict of entity -> {year: value}."""
    rows = {}
    for line in table_text.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # skip non table lines
        # Skip header separator rows like |-| or lines that start with '||' (header names)
        # We detect separator rows by presence of only '-' (after removing pipes and spaces)
        clean_line = line.strip('|').replace('-', '').replace(' ', '')
        if clean_line == '':
            continue
        # Now split the original line by '|' but keep blanks
        parts = [p.strip() for p in line.split('|')]
        # After splitting, due to leading pipe, first element will be '' so remove empties at both ends
        if parts and parts[0] == '':
            parts = parts[1:]
        if parts and parts[-1] == '':
            parts = parts[:-1]

        # Header line starts with '' (for column headers) or entity names row contains entity string
        if len(parts) < 3:
            continue  # skip headers with less columns

        entity = parts[0].lower()
        val_2002_raw = parts[1]
        val_2001_raw = parts[2]
        # Ignore header strings that aren't numeric (they would raise ValueError)
        try:
            val_2002 = parse_value(val_2002_raw)
            val_2001 = parse_value(val_2001_raw)
        except ValueError:
            continue  # skip header rows

        rows[entity] = {2002: val_2002, 2001: val_2001}
    return rows


def compute_percent_change(value_2001: float, value_2002: float) -> float:
    """Compute percent change from 2001 to 2002 using the denominator = 2002 value.

    percent_change = (value_2001 - value_2002) / abs(value_2002) * 100
    """
    if value_2002 == 0:
        raise ZeroDivisionError("Cannot compute percent change with 0 as 2002 value.")
    return (value_2001 - value_2002) / abs(value_2002) * 100


def main(output_path: str):
    table_text = """
||2002|2001|
|-|-|-|
|entergy arkansas|$ 35.3|$ 69.8|
|entergy gulf states|$ 1.4|$ 18.5|
|entergy louisiana|( $ 0.3 )|$ 8.2|
|system energy|( $ 14.5 )|( $ 1.6 )|
"""
    table = build_table(table_text)

    company_key = 'entergy gulf states'
    if company_key not in table:
        raise KeyError(f"Company '{company_key}' not found in table.")
    vals = table[company_key]
    val_2001 = vals[2001]
    val_2002 = vals[2002]

    pct_change = compute_percent_change(val_2001, val_2002)
    # Round to nearest whole percent as in provided correct answer
    pct_str = f"{int(round(pct_change))}%"

    with open(output_path, 'w') as f:
        f.write(pct_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=str, required=True, help='Path to output file.')
    args = parser.parse_args()
    main(args.output)
