import argparse
import re
import json
from decimal import Decimal, ROUND_HALF_UP

# Full scenario description (truncated to the parts we need)
SCENARIO_TEXT = """
third-party sales for the engineered products and solutions segment improved 7% ( 7 % ) in 2016 compared with 2015 , primarily attributable to higher third-party sales of the two acquired businesses ( $ 457 ) , primarily related to the aerospace end market , and increased demand from the industrial gas turbine end market , partially offset by lower volumes in the oil and gas end market and commercial transportation end market as well as pricing pressures in aerospace .

third-party sales for the transportation and construction solutions segment decreased 4% ( 4 % ) in 2016 compared with 2015 , primarily driven by lower demand from the north american commercial transportation end market , which was partially offset by rising demand from the building and construction end market .
"""

# The table provided inside the scenario description
TABLE_TEXT = """
||2016|2015|2014|
|-|-|-|-|
|third-party sales|$ 1802|$ 1882|$ 2021|
|atoi|$ 176|$ 166|$ 180|
"""


def extract_engineered_growth(text: str) -> Decimal:
    """Extract the 2016 vs 2015 growth percentage for the engineered products and solutions segment."""
    pattern = re.compile(r"engineered products and solutions segment.*?([0-9]+)\s*%\s*\(\s*[0-9]+\s*%\s*\).*?2016 compared with 2015", re.IGNORECASE | re.DOTALL)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find engineered segment growth in scenario text.")
    return Decimal(match.group(1)) / Decimal(100)


def extract_transportation_sales_growth(table_text: str) -> Decimal:
    """Compute the growth percentage (2016 vs 2015) for third-party sales of the transportation & construction solutions segment using the table values."""
    # Find the line that starts with |third-party sales|
    for line in table_text.splitlines():
        if line.strip().lower().startswith("|third-party sales"):
            # Split by '|' and remove empty strings
            parts = [p.strip() for p in line.split('|') if p.strip()]
            # parts will look like ['third-party sales', '$ 1802', '$ 1882', '$ 2021']
            if len(parts) < 3:
                raise ValueError("Malformed table line for third-party sales")
            val_2016 = Decimal(parts[1].replace('$', '').replace(',', '').strip())
            val_2015 = Decimal(parts[2].replace('$', '').replace(',', '').strip())
            # growth = (2016-2015)/2015
            growth = (val_2016 - val_2015) / val_2015
            return growth
    raise ValueError("Third-party sales line not found in table text.")


def format_percentage(value: Decimal) -> str:
    """Format a Decimal as a percentage with two decimal places, rounding half up."""
    percent = (value * Decimal(100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the file where the answer will be written')
    args = parser.parse_args()

    engineered_growth = extract_engineered_growth(SCENARIO_TEXT)
    transportation_growth = extract_transportation_sales_growth(TABLE_TEXT)

    difference = engineered_growth - transportation_growth  # how much bigger engineered growth is

    answer = format_percentage(difference)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
