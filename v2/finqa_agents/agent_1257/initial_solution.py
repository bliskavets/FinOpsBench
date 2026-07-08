import argparse
import re
from statistics import mean
import math


def extract_operating_profits(scenario: str):
    """Return the list of operating profit numbers (as ints) for 2013, 2012, 2011."""
    # Find the markdown style table row that starts with operating profit
    pattern = re.compile(r"\|\s*operating profit\s*\|([^\n]+)\n")
    match = pattern.search(scenario.lower())
    if not match:
        raise ValueError("Could not find operating profit row in scenario text")

    row_content = match.group(1)  # e.g. "1045|1083|1063|"
    # Split by '|' and clean each cell
    cells = [cell.strip() for cell in row_content.split('|') if cell.strip()]
    profits = []
    for cell in cells:
        # Remove anything except digits and minus sign
        num_str = re.sub(r"[^0-9\-]", "", cell)
        if num_str:
            profits.append(int(num_str))
    if len(profits) != 3:
        raise ValueError("Expected 3 profit figures (2013, 2012, 2011)")
    return profits  # [2013, 2012, 2011]


def compute_average(profits):
    # Compute arithmetic mean and round to nearest integer as in the sample answer
    avg = mean(profits)
    return str(int(round(avg)))


SCENARIO_TEXT = """
frequency ( aehf ) system , orion , global positioning satellite ( gps ) iii system , geostationary operational environmental satellite r-series ( goes-r ) , and mobile user objective system ( muos ) .
operating profit for our space systems business segment includes our share of earnings for our investment in united launch alliance ( ula ) , which provides expendable launch services to the u.s .
government .
space systems 2019 operating results included the following ( in millions ) : .

----
Table:

||2013|2012|2011|
|-|-|-|-|
|net sales|$ 7958|$ 8347|$ 8161|
|operating profit|1045|1083|1063|
|operating margins|13.1% ( 13.1 % )|13.0% ( 13.0 % )|13.0% ( 13.0 % )|
|backlog at year-end|20500|18100|16000|
----

2013 compared to 2012 space systems 2019 net sales for 2013 decreased $ 389 million , or 5% ( 5 % ) , compared to 2012 .
... (text truncated for brevity in this variable) ...
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    profits = extract_operating_profits(SCENARIO_TEXT)
    answer = compute_average(profits)

    with open(args.output, 'w') as f:
        f.write(answer)

    # Also print for convenience when running directly
    print(answer)


if __name__ == '__main__':
    main()