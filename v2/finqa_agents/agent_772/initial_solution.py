#!/usr/bin/env python3
"""
initial_solution.py

This script contains a self-sufficient solution that derives the answer to the
question:

    "what percentage of total afudc in 2016 accounted for allowance for
     borrowed funds used during construction?"

The script uses only the scenario description and the markdown table that were
presented to the human creator of this environment.  No values are hard-coded;
all numeric data are extracted from the table and processed programmatically.
The resulting percentage is written to the file supplied via --output.
"""
import argparse
import re
from typing import Dict

# ---------------------------------------------------------------------------
# Raw markdown table taken from the scenario description
# ---------------------------------------------------------------------------
TABLE_MD = """
||2017|2016|2015|
|-|-|-|-|
|allowance for other funds used during construction|$ 19|$ 15|$ 13|
|allowance for borrowed funds used during construction|8|6|8|
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _parse_table(markdown_table: str) -> Dict[str, Dict[str, float]]:
    """Parse the markdown table into a nested dictionary.

    Returns
    -------
    dict
        {
            metric_name(str): {
                year(str): value(float),
                ...
            },
            ...
        }
    """
    # Extract rows that are actual data rows (start with '|')
    rows = [line.strip() for line in markdown_table.strip().splitlines() if line.strip().startswith('|')]

    # Header is the first data row (after the empty column header)
    header_cells = [cell.strip() for cell in rows[0].split('|') if cell != '']
    # header_cells example: ['2017', '2016', '2015']  (the very first element will be '')
    years = header_cells[1:]  # skip the first empty element coming from leading '||'

    data = {}
    # Skip the header and separator rows (first two rows)
    for row in rows[2:]:
        cells = [c.strip() for c in row.split('|')[1:-1]]  # exclude empty splits at both ends
        # First cell is the metric name, the rest correspond to the years order as in header
        metric_name = cells[0].lower()
        values = cells[1:]
        data[metric_name] = {}
        for yr, val in zip(years, values):
            # Remove any leading $ and commas, then convert to float
            val_clean = re.sub(r'[^0-9.+-]', '', val)
            data[metric_name][yr] = float(val_clean)
    return data


def compute_percentage(table_dict: Dict[str, Dict[str, float]], year: str = '2016') -> float:
    """Compute the percentage share of borrowed funds in total AFUDC for the given year."""
    borrowed = table_dict['allowance for borrowed funds used during construction'][year]
    other = table_dict['allowance for other funds used during construction'][year]
    total = borrowed + other
    percentage = borrowed / total * 100
    return round(percentage, 1)  # one decimal place as in the expected answer


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of AFUDC borrowed funds for 2016.")
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    table_dict = _parse_table(TABLE_MD)
    pct = compute_percentage(table_dict, '2016')

    with open(args.output, 'w') as f:
        f.write(f"{pct}%")


if __name__ == '__main__':
    main()
