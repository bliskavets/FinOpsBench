import argparse
import re
from statistics import mean

SCENARIO_TEXT = """
operating profit for the segment increased by 15% ( 15 % ) in 2005 compared to 2004 .
operating profit increased by $ 80 million at m&fc mainly due to improved performance on fire control and air defense programs .
performance on surface systems programs contributed to an increase in operating profit of $ 50 million at ms2 .
pt&ts operating profit increased $ 10 million primarily due to improved performance on simulation and training programs .
the increase in backlog during 2006 over 2005 resulted primarily from increased orders on certain platform integration programs in pt&ts .
space systems space systems 2019 operating results included the following : ( in millions ) 2006 2005 2004 .

----
Table:

|( in millions )|2006|2005|2004|
|-|-|-|-|
|net sales|$ 7923|$ 6820|$ 6359|
|operating profit|746|609|489|
|backlog at year-end|18768|15925|16112|
----

net sales for space systems increased by 16% ( 16 % ) in 2006 compared to 2005 .
... (text truncated in this snippet for brevity) ...
"""


def extract_operating_profits(text: str):
    """Extract the operating profit numbers for 2006, 2005, 2004 from the markdown table."""
    # Find the line that starts with a pipe followed by "operating profit"
    pattern = re.compile(r"^\|\s*operating profit\s*\|([^\n]+)$", re.MULTILINE | re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Operating profit row not found in scenario text.")

    # Split the captured group on the pipe to get each cell, strip $, commas and spaces
    cells = match.group(1).split('|')
    profits = []
    for cell in cells:
        cell_clean = cell.strip()
        # remove any $ or commas
        cell_clean = cell_clean.replace('$', '').replace(',', '').strip()
        if cell_clean:
            profits.append(int(cell_clean))

    if len(profits) < 3:
        raise ValueError("Expected three years of operating profit but got fewer.")

    # The markdown table order is 2006, 2005, 2004 – keep all three
    return profits[:3]  # [2006, 2005, 2004]


def compute_average(profits):
    """Compute the rounded average of the list of profits."""
    avg = mean(profits)
    # Round to the nearest whole million following standard rounding rules
    return int(round(avg))


def main(output_path: str):
    profits = extract_operating_profits(SCENARIO_TEXT)
    average_profit = compute_average(profits)
    with open(output_path, 'w') as f:
        f.write(str(average_profit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average operating profit for Space Systems 2004-2006.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()
    main(args.output)
