import argparse
import re

def parse_amount(value_str):
    """Convert amount string like '$ 31739' or '$ 262534' to integer 31739 or 262534"""
    # Remove dollar sign, commas, spaces
    cleaned = re.sub(r'[^0-9]', '', value_str)
    return int(cleaned) if cleaned else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The table extracted from the scenario description (in thousands)
    table_rows = [
        ("2004", "$ 31739"),
        ("2005", "14554"),
        ("2006", "18262"),
        ("2007", "18754"),
        ("2008", "22606"),
        ("years thereafter", "366514"),
        ("total", "472429"),
        ("less : amount representing interest", "209895"),
        ("present value of net minimum lease payments", "$ 262534"),
    ]

    total_payments = None
    interest_amount = None

    for label, value in table_rows:
        if label.strip().lower() == 'total':
            total_payments = parse_amount(value)
        elif 'interest' in label.lower():
            interest_amount = parse_amount(value)

    if total_payments is None or interest_amount is None:
        raise ValueError("Required values not found in the table data")

    portion = (interest_amount / total_payments) * 100  # percentage
    # Round to one decimal as in the correct answer 44.4%
    portion_str = f"{portion:.1f}%"

    with open(args.output, 'w') as f_out:
        f_out.write(portion_str)


if __name__ == '__main__':
    main()