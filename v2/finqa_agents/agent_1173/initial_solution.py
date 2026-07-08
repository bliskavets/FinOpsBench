import argparse, re, json, sys, math

def extract_value(row_line):
    """Given a markdown table row, return the numeric value in the 2nd column (2003)."""
    # split by '|', ignore first empty then columns
    parts = [p.strip() for p in row_line.split('|') if p.strip()!='']
    if len(parts) < 2:
        raise ValueError(f"Cannot parse line: {row_line}")
    raw = parts[1]
    # remove $ , commas , percentage , parentheses
    cleaned = re.sub(r"[^0-9.\-]", "", raw)
    # In this table negative numbers may be shown like -312, after removing symbols we get -312
    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"Cannot convert cleaned value '{cleaned}' from line '{row_line}' to float")


def main(output_path: str):
    # Embedded table as a multiline string (markdown format)
    table = """
|year ended december 31 , ( in millions )|year ended december 31 , 2003|year ended december 31 , 2002|change|
|-|-|-|-|
|treasury services|$ 1927|$ 1818|6% ( 6 % )|
|investor services|1449|1513|-4 ( 4 )|
|institutional trust services ( a )|928|864|7|
|other ( a ) ( b )|-312 ( 312 )|-303 ( 303 )|-3 ( 3 )|
|total treasury & securities services|$ 3992|$ 3892|3% ( 3 % )|
"""

    investor_line = None
    treasury_line = None
    for line in table.strip().split('\n'):
        lower = line.lower()
        if lower.startswith('|treasury services'):
            treasury_line = line
        elif lower.startswith('|investor services'):
            investor_line = line

    if treasury_line is None or investor_line is None:
        raise RuntimeError("Required rows not found in the table.")

    treasury_val = extract_value(treasury_line)
    investor_val = extract_value(investor_line)

    # Compute ratio
    if treasury_val == 0:
        raise ZeroDivisionError("Treasury Services revenue is zero, cannot compute ratio.")

    ratio = investor_val / treasury_val
    # Round to two decimal places as financial ratios typically reported
    ratio_rounded = round(ratio, 2)

    # Write result
    with open(output_path, 'w') as f:
        f.write(str(ratio_rounded))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of Investor Services to Treasury Services revenues for 2003.")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written.')
    args = parser.parse_args()
    main(args.output)
