import argparse
import re

def parse_table(table_str):
    """Parse the markdown style table and return a dict mapping column year to value for the row 'totals'."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # Find the header line (the one that starts with || or | followed by the first header cell)
    header_line = None
    for ln in lines:
        if re.match(r"^\|.*\|$", ln):
            header_line = ln
            break
    if header_line is None:
        raise ValueError("Header line not found in table text")
    headers = [h.strip() for h in header_line.strip('|').split('|') if h]

    # Now find the totals row
    totals_line = None
    for ln in lines:
        if ln.lower().lstrip().startswith('|totals') or ln.lower().lstrip().startswith('totals'):
            totals_line = ln
            break
    if totals_line is None:
        raise ValueError("Totals row not found in table text")
    totals_cells = [c.strip() for c in totals_line.strip('|').split('|') if c]

    # Build mapping year -> value
    if len(headers) != len(totals_cells):
        # Adjust if header first empty cell like "" in ||2008|2007|2006|
        # Remove potential leading empty header
        if headers and headers[0] == '':
            headers = headers[1:]
        if totals_cells and totals_cells[0].lower() == 'totals':
            totals_cells = totals_cells[1:]
            # headers currently like 2008, 2007, 2006  (no first blank)
    # Remove 'totals' label if still present
    if totals_cells and totals_cells[0].lower() == 'totals':
        totals_cells = totals_cells[1:]

    # Ensure same length now
    if len(headers) != len(totals_cells):
        raise ValueError("Header and totals row length mismatch after cleaning")

    year_to_value = {}
    for year, cell in zip(headers, totals_cells):
        # Clean currency formatting -> numeric int
        value = int(re.sub(r'[^0-9]', '', cell))
        year_to_value[int(year)] = value
    return year_to_value


def compute_percent_change(old, new):
    return (new - old) / old * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()

    # The relevant markdown table extracted from the scenario description
    table_str = """
    ||2008|2007|2006|
    |-|-|-|-|
    |recurring tenant improvements|$ 36885|$ 45296|$ 41895|
    |recurring leasing costs|28205|32238|32983|
    |building improvements|9724|8402|8122|
    |totals|$ 74814|$ 85936|$ 83000|
    """

    year_to_total = parse_table(table_str)

    total_2006 = year_to_total[2006]
    total_2007 = year_to_total[2007]

    pct_change = compute_percent_change(total_2006, total_2007)

    # Round to one decimal as in expected answer (3.5%)
    answer = f"{pct_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
