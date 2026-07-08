import argparse
import re

def extract_value(line):
    """Extract the 2011 numeric value from a markdown table row."""
    # The pattern of the row after split by '|': ['', '<label>', '<2011>', '<2010>', '<2009>', '']
    parts = line.split('|')
    if len(parts) < 3:
        raise ValueError(f"Unexpected row format: {line}")
    raw_val = parts[2]  # 2011 column value
    # Clean: remove $, commas, spaces, parentheses
    cleaned = re.sub(r'[\$,() ]', '', raw_val)
    if cleaned == '':
        raise ValueError(f"Could not parse numeric value from: {raw_val}")
    return float(cleaned)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The relevant table from the scenario (kept as raw markdown).
    table_markdown = """
    | |2011|2010|2009|
    |-|-|-|-|
    |interest and dividend income|$ 519|$ 311|$ 407|
    |other expense net|-104 ( 104 )|-156 ( 156 )|-81 ( 81 )|
    |total other income and expense|$ 415|$ 155|$ 326|
    """.strip()

    # Locate the lines we need
    int_div_line = None
    total_other_line = None
    for line in table_markdown.splitlines():
        line = line.strip()
        if line.lower().startswith('|interest and dividend income'):
            int_div_line = line
        elif line.lower().startswith('|total other income and expense'):
            total_other_line = line

    if int_div_line is None or total_other_line is None:
        raise RuntimeError("Required rows not found in the table text.")

    interest_dividend = extract_value(int_div_line)
    total_other_income = extract_value(total_other_line)

    percent = (interest_dividend / total_other_income) * 100
    # Round to the nearest whole percent as in the expected answer
    answer = str(int(round(percent)))

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()