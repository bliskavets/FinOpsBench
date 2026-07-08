import argparse
import re

def extract_number(value_str):
    """Convert a string like '$ 308' or '$ 270' to int."""
    # remove dollar sign, commas, spaces
    cleaned = value_str.replace('$', '').replace(',', '').strip()
    return int(cleaned)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='output file path')
    args = parser.parse_args()

    # Data extracted from the provided table (hard-coded for this initial solution)
    liability_balance_jan_1_2014 = '$ 308'
    liability_balance_dec_31_2014 = '$ 270'

    start_val = extract_number(liability_balance_jan_1_2014)
    end_val = extract_number(liability_balance_dec_31_2014)

    change_2014 = abs(start_val - end_val)  # absolute change during the year

    # Write the answer to the designated output file
    with open(args.output, 'w') as f:
        f.write(str(change_2014))

if __name__ == '__main__':
    main()
