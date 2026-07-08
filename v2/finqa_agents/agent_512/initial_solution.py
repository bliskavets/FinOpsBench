import argparse, re, textwrap, sys

def extract_values(table_text):
    """Extract the 2003 and 2002 values for state and local income taxes after federal income tax effects."""
    # Regex to capture row with the proper header and the next three columns
    # The table header order is | 2003 | 2002 | 2001 |
    pattern = re.compile(r"\|\s*state and local income taxes after federal income tax effects\s*\|([^|]*)\|([^|]*)\|", re.IGNORECASE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Required row not found in the table text.")
    val_2003_raw, val_2002_raw = match.group(1).strip(), match.group(2).strip()

    def _to_float(s):
        # remove any percent signs, parentheses, commas, spaces
        s = s.replace('%', '').replace('(', '').replace(')', '').strip()
        return float(s)

    return _to_float(val_2003_raw), _to_float(val_2002_raw)


def calculate_percentage_decrease(old_value, new_value):
    """Return percentage change from old_value (2002) to new_value (2003)."""
    return (new_value - old_value) / old_value * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be stored.')
    args = parser.parse_args()

    scenario_with_table = textwrap.dedent("""
    ||2003|2002|2001|
    |statutory tax rate|35.0% ( 35.0 % )|35.0% ( 35.0 % )|35.0% ( 35.0 % )|
    |effects of foreign operations ( a )|-0.4 ( 0.4 )|5.6|-0.7 ( 0.7 )|
    |state and local income taxes after federal income tax effects|2.2|3.9|3.0|
    |other federal tax effects|-0.2 ( 0.2 )|-2.4 ( 2.4 )|-0.2 ( 0.2 )|
    |effective tax rate|36.6% ( 36.6 % )|42.1% ( 42.1 % )|37.1% ( 37.1 % )|
    """)

    # Extract the needed values
    value_2003, value_2002 = extract_values(scenario_with_table)

    # Compute the percentage decrease (negative value indicates decrease)
    pct_change = calculate_percentage_decrease(value_2002, value_2003)

    # We want to format with one decimal place and include the percent sign
    answer = f"{pct_change:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()