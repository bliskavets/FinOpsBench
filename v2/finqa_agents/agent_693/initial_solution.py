import argparse, re, json, sys, textwrap

def extract_number(token: str) -> float:
    """Convert a string like '$ 9,299' or '$ 9299' into float 9299"""
    # remove anything that is not digit or dot or minus
    cleaned = re.sub(r"[^0-9.\-]", "", token)
    if cleaned == "":
        raise ValueError(f"Unable to extract number from token '{token}'")
    return float(cleaned)


def compute_income_to_capital_ratio(table_markdown: str) -> str:
    """Given the markdown table text, compute bermuda 2009 net income / capital ratio as percentage string."""
    # Split table into lines and look for the two rows of interest
    lines = [ln.strip() for ln in table_markdown.strip().splitlines() if ln.strip().startswith("|")]

    capital_line = None
    income_line = None
    for ln in lines:
        # We rely on the part before first '|' (after stripping initial '|') to identify row
        content = ln.strip().lstrip('|').split('|')[0].strip().lower()
        if 'statutory capital and surplus' in content:
            capital_line = ln
        elif 'statutory net income' in content:
            income_line = ln

    if capital_line is None or income_line is None:
        raise ValueError("Required rows not found in table")

    # Extract the second column (Bermuda Subsidiaries 2009)
    def second_column_value(line):
        cols = [c.strip() for c in line.strip().split('|') if c.strip() != '']
        if len(cols) < 2:
            raise ValueError("Row does not have at least two columns: " + line)
        return extract_number(cols[1])

    capital_2009 = second_column_value(capital_line)
    income_2009 = second_column_value(income_line)

    ratio_percent = round((income_2009 / capital_2009) * 100, 1)
    # Ensure one decimal place formatting without trailing zeros like 26.0 => 26.0%
    if ratio_percent.is_integer():
        ratio_str = f"{int(ratio_percent)}%"
    else:
        ratio_str = f"{ratio_percent}%"
    return ratio_str


def main(output_path: str):
    # Embed the markdown table exactly as provided in the scenario description
    table_markdown = textwrap.dedent("""
    |( in millions of u.s . dollars )|bermuda subsidiaries 2009|bermuda subsidiaries 2008|bermuda subsidiaries 2007|bermuda subsidiaries 2009|bermuda subsidiaries 2008|2007|
    |-|-|-|-|-|-|-|
    |statutory capital and surplus|$ 9299|$ 6205|$ 8579|$ 5801|$ 5368|$ 5321|
    |statutory net income|$ 2472|$ 2196|$ 1535|$ 870|$ 818|$ 873|
    """)

    answer = compute_income_to_capital_ratio(table_markdown)

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file. The script will write the answer string here.')
    args = parser.parse_args()
    main(args.output)
