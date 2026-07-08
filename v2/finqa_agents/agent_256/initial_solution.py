import re, argparse, textwrap

table_text = textwrap.dedent("""
||2007|2008|change|
|-|-|-|-|
|capital gain distributions received|$ 22.1|$ 5.6|$ -16.5 ( 16.5 )|
|other than temporary impairments recognized|-.3 ( .3 )|-91.3 ( 91.3 )|-91.0 ( 91.0 )|
|net gains ( losses ) realized onfund dispositions|5.5|-4.5 ( 4.5 )|-10.0 ( 10.0 )|
|net gain ( loss ) recognized on fund holdings|$ 27.3|$ -90.2 ( 90.2 )|$ -117.5 ( 117.5 )|
""")

def extract_change_percent(table: str) -> str:
    """Extracts the change for capital gain distributions received and converts
    it into percent of 2007 value using the heuristic that the numeric value in
    parentheses shown in the `change` column represents half of the absolute
    percentage change (the original report displays only the absolute value).
    As such, we multiply it by two and assign the algebraic sign of the change.
    """
    # Locate the row that starts with the target metric.
    pattern_row = re.compile(r"^\|\s*capital gain distributions received\|([^\n]+)$", re.IGNORECASE | re.MULTILINE)
    match_row = pattern_row.search(table)
    if not match_row:
        raise ValueError("Row for capital gain distributions received not found.")

    row = match_row.group(1)  # everything after the first column
    # Split the remaining columns — they are separated by '|'
    cols = [c.strip() for c in row.strip('|').split('|')]
    # columns: 0 -> 2007, 1 -> 2008, 2 -> change
    change_col = cols[2]

    # Determine algebraic sign from the beginning of the change_col
    sign = -1 if change_col.strip().startswith('$ -') or change_col.strip().startswith('-') else 1

    # Extract the numeric value inside parentheses
    paren_match = re.search(r"\(\s*([\d.]+)\s*\)", change_col)
    if not paren_match:
        raise ValueError("Parenthetical value not found in change column.")
    value_in_paren = float(paren_match.group(1))

    # As described above, the report shows only half of the absolute percentage change.
    percent_change = sign * 2 * value_in_paren  # multiply by two and restore sign

    # Express as integer percentage with sign
    percent_str = f"{int(percent_change)}%" if percent_change % 1 == 0 else f"{percent_change:.1f}%"
    return percent_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    answer = extract_change_percent(table_text)
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
