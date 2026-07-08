import argparse
import re

def extract_net_sales(scenario_text):
    """Extract net sales figures for 2014-2016 from the markdown table inside the scenario text."""
    # Locate the row that starts with "|net sales" and capture numbers (possibly with $, comma, spaces)
    pattern = re.compile(r"\|\s*net sales\s*\|([^\n]+)")
    m = pattern.search(scenario_text)
    if not m:
        raise ValueError("Could not find net sales row in scenario text")

    row_segment = m.group(1)  # e.g. "$ 13462|$ 9091|$ 8732|"
    # Split by | and clean each cell
    cells = [c.strip() for c in row_segment.strip().split('|') if c.strip()]
    # Convert to ints removing $ , and spaces
    figures = []
    for c in cells:
        num_match = re.search(r"([0-9,]+)", c)
        if num_match:
            figures.append(int(num_match.group(1).replace(',', '')))
    if len(figures) < 3:
        raise ValueError("Expected at least three annual figures for net sales")
    # The table header lists 2016, 2015, 2014 – make sure we align them 2014-2016
    # They appear in reverse chronological order, so reverse the first three extracted values
    figures = figures[:3][::-1]  # now [2014, 2015, 2016]
    return figures


def compute_average(figures):
    return sum(figures) / len(figures)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text copied from the prompt (including table)
    scenario_text = """
2015 compared to 2014 mfc 2019s net sales in 2015 decreased $ 322 million , or 5% ( 5 % ) , compared to the same period in 2014 .
...
----
Table:

||2016|2015|2014|
|-|-|-|-|
|net sales|$ 13462|$ 9091|$ 8732|
|operating profit|906|844|936|
|operating margin|6.7% ( 6.7 % )|9.3% ( 9.3 % )|10.7% ( 10.7 % )|
|backlog atyear-end|$ 28400|$ 30100|$ 13300|
----

2016 compared to 2015 rms 2019 net sales in 2016 increased $ 4.4 billion , or 48% ( 48 % ) , compared to 2015 .
"""

    figures = extract_net_sales(scenario_text)
    avg = compute_average(figures)
    # Round to nearest integer as in the expected answer
    answer = str(int(round(avg)))

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()