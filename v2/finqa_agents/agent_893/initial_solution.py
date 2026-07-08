import argparse, textwrap, re, sys, math

def extract_numbers_from_table(table_str):
    """Parse the markdown like table and return tuple (class_a, class_b) for balance row."""
    lines = [ln.strip() for ln in table_str.splitlines() if ln.strip()]
    balance_row = None
    for ln in lines:
        # row lines start with |balance at december 31 2017
        if ln.lower().startswith('|balance at december 31 2017'):
            balance_row = ln
            break
    if not balance_row:
        raise ValueError('Balance row for 2017 not found in table')

    # remove leading and trailing '|'
    if balance_row.startswith('|'):
        balance_row = balance_row[1:]
    if balance_row.endswith('|'):
        balance_row = balance_row[:-1]

    parts = [p.strip() for p in balance_row.split('|')]
    # Expected parts: [description, class_a_value, class_b_value]
    if len(parts) < 3:
        raise ValueError('Unexpected table row format')
    class_a_str, class_b_str = parts[1], parts[2]

    # Remove any non digit or minus characters and possible commas/parentheses
    def clean_num(s):
        # remove parenthesis and commas
        s_clean = s.replace(',', '')
        # extract first possible integer (can have minus sign)
        match = re.search(r'-?\d+', s_clean)
        if not match:
            raise ValueError(f'Could not parse number from {s}')
        return int(match.group(0))

    class_a_val = clean_num(class_a_str)
    class_b_val = clean_num(class_b_str)
    return class_a_val, class_b_val


def compute_percentage(class_a, class_b, decimals=1):
    if class_b == 0:
        raise ZeroDivisionError('class_b value is zero, cannot compute percentage')
    percentage = (class_a / class_b) * 100.0
    # round to specified decimals following typical financial rounding (half away from zero)
    return round(percentage + 1e-8, decimals)  # tiny epsilon to avoid floating artefacts


def main(output_path):
    # Multiline string extracted from the scenario description.
    # It contains only the markdown part of the table – that is enough for our parsing.
    table_md = textwrap.dedent("""
        |balance at december 31 2016|2014|2014|
        |issue of shares on business combination at july 3 2017|427709|717111|
        |issue of shares upon vesting of restricted stock units ( 1 )|290|2014|
        |issue of shares on exercises of stock options ( 1 )|256|2014|
        |stock repurchase program ( 2 ) ( 3 )|-6047 ( 6047 )|-10126 ( 10126 )|
        |balance at december 31 2017|422208|706985|
    """)

    class_a_val, class_b_val = extract_numbers_from_table(table_md)
    perc = compute_percentage(class_a_val, class_b_val, decimals=1)
    answer = f"{perc}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Compute the balance of class A common stock as percentage of class B.')
    parser.add_argument('--output', required=True, help='Path to write the answer.')
    args = parser.parse_args()
    main(args.output)
