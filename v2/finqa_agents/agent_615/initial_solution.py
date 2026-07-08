import argparse
import re

def parse_percentage(value_str):
    """Convert a string like '1.58%' or ' 35.00 %' to float 1.58"""
    # Remove anything that is not digit, dot, or minus
    cleaned = re.sub(r'[^0-9.\-]', '', value_str)
    if cleaned == '':
        raise ValueError(f"Cannot parse numeric value from '{value_str}'")
    return float(cleaned)


def main(output_path: str):
    # Synthetic representation of the markdown table extracted from the scenario
    table_data = {
        'weighted-average grant date fair value': '$ 4.75',
        'weighted-average volatility ( 1 )': '35.00% ( 35.00 % )',
        'weighted-average risk-free rate ( 2 )': '1.58% ( 1.58 % )',
        'dividend yield': '1.00% ( 1.00 % )',
        'expected term ( in years ) ( 3 )': '5.4'
    }

    # Extract the relevant numeric values
    risk_free_str = table_data['weighted-average risk-free rate ( 2 )']
    dividend_yield_str = table_data['dividend yield']

    # In the original text, the values are duplicated (e.g., '1.58% ( 1.58 % )').
    # We'll split by whitespace and take the first token that looks like a percentage.
    risk_free_val = None
    for token in risk_free_str.split():
        if '%' in token:
            risk_free_val = parse_percentage(token)
            break
    if risk_free_val is None:  # Fallback – parse the whole string
        risk_free_val = parse_percentage(risk_free_str)

    dividend_val = None
    for token in dividend_yield_str.split():
        if '%' in token:
            dividend_val = parse_percentage(token)
            break
    if dividend_val is None:
        dividend_val = parse_percentage(dividend_yield_str)

    # Compare the two values
    answer = 'yes' if risk_free_val > dividend_val else 'no'

    # Write the answer to the provided output path
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initial solution for the finance QA scenario.')
    parser.add_argument('--output', type=str, required=True, help='Path to write the answer.')
    args = parser.parse_args()
    main(args.output)
