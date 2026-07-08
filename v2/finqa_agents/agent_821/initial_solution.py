import argparse, re, json, textwrap

def parse_income_tax_values(scenario_text: str):
    """Extract numeric values for the row labelled 'income tax benefit realized' from the table embedded in the scenario text.
    Returns list of floats (or ints)."""
    # Find the table part between the ---- delimiters (first appearance)
    pattern_table = r"----\nTable:(.*?)----"  # non-greedy
    m = re.search(pattern_table, scenario_text, flags=re.S)
    if not m:
        raise ValueError("Table not found in the scenario text")
    table_block = m.group(1)
    # Each row separated by newlines; locate the row that starts with the desired label (case-insensitive, strip pipes)
    rows = [r.strip() for r in table_block.strip().splitlines() if r.strip()]
    target_row = None
    for row in rows:
        # remove leading and trailing pipes and spaces
        cleaned = row.strip('|').strip()
        if cleaned.lower().startswith('income tax benefit realized'):
            target_row = cleaned
            break
    if target_row is None:
        raise ValueError("Target row not found in the table")
    # the row is like: income tax benefit realized|2|3|6|
    # Split by '|' and drop first element (label)
    parts = [p.strip() for p in target_row.split('|')]
    # Ensure at least 4 columns (label + 3 years)
    if len(parts) < 4:
        raise ValueError("Unexpected number of columns in the income tax row")
    # Convert numeric strings (may include $ or commas) to float
    nums = []
    for value_str in parts[1:4]:
        value_str_clean = value_str.replace('$', '').replace(',', '').strip()
        if value_str_clean:
            nums.append(float(value_str_clean))
    return nums


def compute_average(values):
    if not values:
        raise ValueError("No values provided to compute average")
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer string')
    args = parser.parse_args()

    # Scenario description (excerpt + table) as provided in the prompt
    scenario_text = textwrap.dedent('''
    the following table provides the weighted average assumptions used in the black-scholes option-pricing model for grants and the resulting weighted average grant date fair value per share of stock options granted for the years ended december 31: .

    ----
    Table:

    ||2018|2017|2016|
    |-| -|-|-|
    |intrinsic value|$ 9|$ 10|$ 18|
    |exercise proceeds|7|11|15|
    |income tax benefit realized|2|3|6|
    ----

    stock units during 2018 , 2017 and 2016 , the company granted rsus to certain employees under the 2007 plan and 2017 omnibus plan , as applicable .
    rsus generally vest based on continued employment with the company over periods ranging from one to three years. .
    ''')

    values = parse_income_tax_values(scenario_text)
    avg_value = compute_average(values)
    # Round to 2 decimal places as per sample answer formatting
    answer = f"{avg_value:.2f}".rstrip('0').rstrip('.') if avg_value % 1 != 0 else f"{int(avg_value)}"

    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()