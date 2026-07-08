import argparse, re, json, sys, math, textwrap

def extract_amount(row: str):
    """Extract the first numeric value (int or float) from the given table row string"""
    # remove common table decorations
    row_clean = row.replace("|", " ").replace(",", "")
    match = re.search(r"(-?\$?\(?\d+[.]?\d*)", row_clean)
    if not match:
        raise ValueError(f"Could not find numeric value in row: {row}")
    num_str = match.group(1)
    # remove $ and parentheses
    num_str = num_str.strip("$")
    if num_str.startswith("(") and num_str.endswith(")"):
        num_str = '-' + num_str[1:-1]
    return float(num_str)


def compute_percentual_decrease(table_text: str) -> str:
    # split into lines
    lines = [l.strip().lower() for l in table_text.strip().splitlines() if l.strip()]
    # find rows
    beginning_row = None
    end_row = None
    for line in lines:
        if 'cash and cash equivalents beginning of period' in line:
            beginning_row = line
        elif 'cash and cash equivalents end of period' in line:
            end_row = line
    if beginning_row is None or end_row is None:
        raise ValueError("Required rows not found in table text")
    beginning = extract_amount(beginning_row)
    end = extract_amount(end_row)
    decrease_pct = (beginning - end) / beginning * 100
    # Round to two decimals following standard financial rounding
    return f"{decrease_pct:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The table text is embedded here exactly as provided (without the markdown decorations around it)
    table_text = textwrap.dedent("""
    ||for the year ended december 31 2004 ( in thousands )|
    |-|-|
    |cash provided by operating activities|$ 161113|
    |cash used in investing activities|-154273 ( 154273 )|
    |cash used by financing activities|-11333 ( 11333 )|
    |decrease in cash and cash equivalents|-4493 ( 4493 )|
    |cash and cash equivalents beginning of period|34968|
    |cash and cash equivalents end of period|$ 30475|
    """)

    answer = compute_percentual_decrease(table_text)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()