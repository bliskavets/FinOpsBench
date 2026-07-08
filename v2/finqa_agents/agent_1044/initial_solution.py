"""Initial solution that calculates the percent change in net revenue from 2015 to 2016
based on the table embedded in the scenario description.

The script should be executed as:
python initial_solution.py --output <output_file>

It will write the answer (a string, without extra spaces or punctuation) into the
specified output file.
"""

import argparse
import textwrap
import re

SCENARIO_TABLE = textwrap.dedent(
    """
    ||amount ( in millions )|
    |-| -|
    |2015 net revenue|$ 5829|
    |retail electric price|289|
    |louisiana business combination customer credits|107|
    |volume/weather|14|
    |louisiana act 55 financing savings obligation|-17 ( 17 )|
    |other|-43 ( 43 )|
    |2016 net revenue|$ 6179|
    """
)

def extract_net_revenues(table_markdown: str):
    """Extract 2015 and 2016 net revenue figures from the markdown table.

    Returns
    -------
    tuple(float, float)
        (net_rev_2015, net_rev_2016)
    """
    # Find lines that start with a vertical bar and contain '2015' or '2016' and 'net revenue'
    net_2015 = None
    net_2016 = None
    # Split by lines, ignore separator lines (the one with |-| -|)
    for line in table_markdown.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        # Remove leading and trailing '|'
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 2:
            continue
        label = cells[0].lower()
        value_raw = cells[1]
        if '2015 net revenue' in label:
            net_2015 = _parse_dollar_value(value_raw)
        elif '2016 net revenue' in label:
            net_2016 = _parse_dollar_value(value_raw)
    if net_2015 is None or net_2016 is None:
        raise ValueError("Could not find both 2015 and 2016 net revenue values in the table.")
    return float(net_2015), float(net_2016)

def _parse_dollar_value(value: str):
    """Parse a value that can be of the form `$ 5829` or `5829` etc and return float."""
    # Remove dollar sign, commas, parentheses, and anything non-digit/decimal/negative sign
    cleaned = re.sub(r'[^0-9.\-]', '', value)
    if cleaned == '':
        raise ValueError(f"Cannot parse numeric value from '{value}'")
    return float(cleaned)

def compute_percent_change(old: float, new: float):
    """Compute percent change from `old` to `new` rounded to two decimals."""
    change = (new - old) / old * 100
    return round(change, 2)

def main():
    parser = argparse.ArgumentParser(description="Compute percent change in net revenue from 2015 to 2016.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    net_2015, net_2016 = extract_net_revenues(SCENARIO_TABLE)
    percent_change = compute_percent_change(net_2015, net_2016)

    # Format as string with two decimal places followed by % as in the expected answer
    answer = f"{percent_change:.2f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()