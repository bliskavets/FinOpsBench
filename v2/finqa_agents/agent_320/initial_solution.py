import argparse
import re
import json

SCENARIO_TEXT = """
aeronautics our aeronautics business segment is engaged in the research , design , development , manufacture , integration , sustainment , support and upgrade of advanced military aircraft , including combat and air mobility aircraft , unmanned air vehicles and related technologies .
aeronautics 2019 major programs include the f-35 lightning ii joint strike fighter , c-130 hercules , f-16 fighting falcon , c-5m super galaxy and f-22 raptor .
aeronautics 2019 operating results included the following ( in millions ) : .

----
Table:

||2015|2014|2013|
|-|-|-|-|
|net sales|$ 15570|$ 14920|$ 14123|
|operating profit|1681|1649|1612|
|operating margins|10.8% ( 10.8 % )|11.1% ( 11.1 % )|11.4% ( 11.4 % )|
|backlog at year-end|$ 31800|$ 27600|$ 28000|
----

2015 compared to 2014 aeronautics 2019 net sales in 2015 increased $ 650 million , or 4% ( 4 % ) , compared to 2014 .
... (rest of scenario truncated for brevity in this embedded string) ...
"""


def extract_backlog_values(text: str):
    """Extract backlog numbers for 2015, 2014, 2013 from the markdown table in the
    scenario text. Returns a list of integers in the order they appear in
    the table row (2015, 2014, 2013)."""
    # Find the table row that starts with "|backlog at year-end"
    pattern = r"\|\s*backlog at year-end\s*\|([^\n]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Backlog row not found in scenario text")

    # The capturing group contains the three pipe-separated cells with the numbers
    row_remainder = match.group(1)
    # Split by pipe and strip spaces
    cells = [cell.strip() for cell in row_remainder.split('|') if cell.strip()]
    if len(cells) < 3:
        raise ValueError("Unexpected backlog row format – expected at least three year values")

    values = []
    for cell in cells[:3]:  # we only need first three values (2015, 2014, 2013)
        # Remove any leading $ or commas and extract digits
        num_match = re.search(r"([0-9,]+)", cell)
        if not num_match:
            raise ValueError(f"Could not parse numeric value from cell: {cell}")
        num_str = num_match.group(1).replace(',', '')
        values.append(int(num_str))
    return values


def compute_average(numbers):
    return sum(numbers) / len(numbers)


def main():
    parser = argparse.ArgumentParser(description="Compute average backlog from scenario")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    backlog_values = extract_backlog_values(SCENARIO_TEXT)
    average_backlog = int(compute_average(backlog_values))  # Convert to integer as in expected answer

    with open(args.output, 'w') as f:
        f.write(str(average_backlog))


if __name__ == '__main__':
    main()