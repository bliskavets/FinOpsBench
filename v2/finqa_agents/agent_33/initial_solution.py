import argparse
import re

# Scenario table embedded as a multiline string for parsing
TABLE_STR = """
|( in millions )|2016|2015|
|general and administrative expense|$ -80.9 ( 80.9 )|$ -70.1 ( 70.1 )|
|defined benefit plan income|2.9|6.1|
|defined benefit plan recognition of actuarial losses|-1.9 ( 1.9 )|-2.5 ( 2.5 )|
|norcraft transaction costs ( a )|2014|-15.1 ( 15.1 )|
|total corporate expenses|$ -79.9 ( 79.9 )|$ -81.6 ( 81.6 )|
"""

def clean_numeric(value: str) -> float:
    """Convert a string representation of a number that may contain
    currency symbols, parentheses and spaces into a float.
    If the number is presented as a negative with a leading minus or with
    parentheses, the absolute numeric value is returned (because the
    ratio in the question uses absolute figures).
    """
    # Remove dollar signs and commas and spaces
    value = value.replace('$', '').replace(',', '').strip()
    # Detect if value is in parentheses which indicates a negative number
    if '(' in value and ')' in value:
        value = value.replace('(', '').replace(')', '')
    # Remove any leading plus or minus signs for absolute value purposes
    value = value.lstrip('+-')
    try:
        return float(value)
    except ValueError:
        # In case there are multiple tokens, pick the first numeric part
        match = re.search(r"[-+]?[0-9]*\.?[0-9]+", value)
        if match:
            return float(match.group())
        else:
            raise


def extract_values(table_str: str):
    """Parse the markdown-like table and return the 2015 values for the
    required rows as a dictionary."""
    # Prepare regex for parsing table rows of the form |row|2016|2015|
    pattern = re.compile(r"\|([^|]+)\|([^|]+)\|([^|]+)\|")
    data_2015 = {}
    for line in table_str.strip().split('\n'):
        match = pattern.match(line.strip())
        if not match:
            continue
        row_name = match.group(1).strip().lower()
        value_2015 = match.group(3).strip()
        data_2015[row_name] = value_2015
    return data_2015


def compute_ratio():
    data_2015 = extract_values(TABLE_STR)

    income_str = data_2015.get('defined benefit plan income')
    loss_str = data_2015.get('defined benefit plan recognition of actuarial losses')

    if income_str is None or loss_str is None:
        raise ValueError("Required data not found in table.")

    income_val = clean_numeric(income_str)
    loss_val = clean_numeric(loss_str)

    # The ratio uses absolute value of actuarial losses
    ratio = income_val / loss_val if loss_val != 0 else None
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Compute the required ratio and write to output file.")
    parser.add_argument('--output', required=True, help='Path to the output file to write the answer.')
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
