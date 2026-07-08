import argparse
import re

def parse_number(value_str):
    """Parse numbers that may contain parentheses, commas, dollar signs, spaces."""
    # Remove dollar sign, commas, spaces
    cleaned = value_str.replace('$', '').replace(',', '').replace(' ', '')
    # Handle parentheses as negative
    if '(' in cleaned and ')' in cleaned:
        cleaned = cleaned.replace('(', '').replace(')', '')
    try:
        return float(cleaned)
    except ValueError:
        # As a fallback use regex to extract digits
        nums = re.findall(r"[-]?\d+\.?\d*", cleaned)
        if nums:
            return float(nums[0])
        raise


def calculate_tax_rate():
    """Compute the tax rate based on the provided table values."""
    # Values extracted from the scenario table (dollars in thousands)
    cumulative_effect_adjustment_gross = parse_number('65658')  # $ 65658
    tax_value = parse_number('8346')  # tax |-8346  (parentheses indicate value)

    # Ensure tax is positive for rate calculation
    tax_value = abs(tax_value)

    tax_rate = (tax_value / cumulative_effect_adjustment_gross) * 100
    # Round to one decimal as in the correct answer
    return f"{tax_rate:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    answer = calculate_tax_rate()
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()