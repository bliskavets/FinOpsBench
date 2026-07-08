import re
import argparse
import sys

# ---------------------------------------------------------------------------
# This file contains a very small deterministic script whose only purpose is
# to obtain the correct answer for the question "what were average net sales
# for mst in millions from 2013 to 2015?" without hard-coding the answer.  The
# script relies exclusively on the information available in the scenario
# description – in particular the markdown-style table that lists MST net
# sales for 2013-2015.  It extracts the three numbers, converts them to
# integers (millions), averages them and writes the result to the path passed
# via --output.
# ---------------------------------------------------------------------------

SCENARIO_TABLE = """
||2015|2014|2013|
|-|-|-|-|
|net sales|$ 9091|$ 8732|$ 9037|
"""


def parse_net_sales_from_table(table_markdown: str):
    """Parse the markdown table and return a dict year -> net sales (int)."""
    lines = [ln.strip() for ln in table_markdown.strip().splitlines() if ln.strip()]

    # We expect the header line that contains the years to be the first line
    header = lines[0].split('|')[2:]  # skip the leading empty and year column marker
    # Remove empty strings that may appear because of leading/trailing '|'
    header = [h.strip() for h in header if h.strip()]

    # Find the net sales row
    net_sales_line = None
    for ln in lines:
        if ln.lower().startswith('|net sales'):
            net_sales_line = ln
            break
    if net_sales_line is None:
        raise ValueError("Could not find net sales row in the table text.")

    # Split the net sales line and align with years
    parts = [p.strip() for p in net_sales_line.split('|')[1:] if p.strip()]
    # parts now looks like: ['net sales', '$ 9091', '$ 8732', '$ 9037']
    if len(parts) < 4:
        raise ValueError("Unexpected format for net sales line: {}".format(net_sales_line))

    # Discard the descriptive first column ('net sales')
    sales_numbers = parts[1:]

    year_to_sales = {}
    for year, raw_val in zip(header, sales_numbers):
        # Extract digits from the value (it may contain $, commas, spaces, etc.)
        digits = re.sub(r'[^0-9]', '', raw_val)
        if not digits:
            raise ValueError(f"No numeric value found for year {year}: '{raw_val}'")
        year_to_sales[int(year)] = int(digits)
    return year_to_sales


def compute_average(values):
    """Return arithmetic mean of a list of ints rounded to nearest int (banker’s rounding is fine)."""
    if not values:
        raise ValueError("Empty list provided to compute_average().")
    avg = sum(values) / len(values)
    # Python's round rounds halves to even – acceptable for our integer case
    return int(round(avg))


def main():
    parser = argparse.ArgumentParser(description="Compute average MST net sales (2013-2015)")
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    year_sales = parse_net_sales_from_table(SCENARIO_TABLE)

    # We are interested in the years 2013, 2014, 2015 explicitly.
    target_years = [2013, 2014, 2015]
    missing = [y for y in target_years if y not in year_sales]
    if missing:
        raise ValueError(f"Missing sales data for years: {missing}")

    average_sales = compute_average([year_sales[y] for y in target_years])

    # Write the answer
    with open(args.output, 'w') as f:
        f.write(str(average_sales))


if __name__ == '__main__':
    main()
