import argparse
from tools import get_cash_to_debt_ratio, difference

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the final answer to')
    args = parser.parse_args()

    # Step 1: gather the needed ratios through the provided tools
    ratio_2006 = get_cash_to_debt_ratio(2006)
    ratio_2005 = get_cash_to_debt_ratio(2005)

    # Step 2: compute the change in percentage points
    change_pp = difference(ratio_2006, ratio_2005)

    # Step 3: normalise answer formatting (remove trailing zeros and dot)
    answer_str = str(change_pp).rstrip('0').rstrip('.') if '.' in str(change_pp) else str(change_pp)

    with open(args.output, 'w') as f:
        f.write(answer_str)

if __name__ == '__main__':
    main()