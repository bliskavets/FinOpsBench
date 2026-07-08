import argparse, json, sys, textwrap, re

def extract_operating_profits(table_str):
    """Very small helper that extracts the operating profit numbers for 2012 and 2011
    from the table that is embedded inside the scenario description.
    Args:
        table_str (str): the entire scenario text which contains a markdown style table.
    Returns:
        dict: year->value mapping for 2012 and 2011 (as floats)
    """
    # Find the markdown table between the ---- lines
    # We search for lines that look like a markdown header with |2012|2011|
    table_lines = []
    in_table = False
    for line in table_str.splitlines():
        if re.match(r"^\|\|?\s*2012\s*\|", line):
            in_table = True
        if in_table:
            table_lines.append(line)
            # table ends when we hit an empty separator line or a line not starting with |
            if line.strip() == "----":
                break
    # Now look for the line that contains operating profit
    profits = {}
    for line in table_lines:
        if line.lower().startswith("|operating profit"):
            # split by | and strip
            parts = [p.strip() for p in line.strip().split("|") if p.strip()]
            # parts should be like ['operating profit','737','645','713']
            if len(parts) >= 3:
                profits['2012'] = float(parts[1])
                profits['2011'] = float(parts[2])
            break
    return profits


SCENARIO_TEXT = textwrap.dedent("""
2011 compared to 2010 mfc 2019s net sales for 2011 increased $ 533 million , or 8% ( 8 % ) , compared to 2010 .
...
|operating profit|737|645|713|
...
""")
# For this initial solution we embed only the table part of the scenario to keep the script short.
TABLE_TEXT = textwrap.dedent("""
||2012|2011|2010|
|-|-|-|-|
|net sales|$ 7579|$ 7132|$ 7443|
|operating profit|737|645|713|
|operating margins|9.7% ( 9.7 % )|9.0% ( 9.0 % )|9.6% ( 9.6 % )|
|backlog at year-end|10700|10500|10600|
""")

def compute_growth_rate(profits):
    op_2012 = profits['2012']
    op_2011 = profits['2011']
    growth_rate = (op_2012 - op_2011) / op_2011 * 100
    # round to one decimal place like financial statements usually do
    return round(growth_rate, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    profits = extract_operating_profits(TABLE_TEXT)
    rate = compute_growth_rate(profits)
    answer = f"{rate}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()