import json
import argparse

# Initial solution computes net change in other unrealized comprehensive income between 2000 and 2001

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be saved')
    args = parser.parse_args()

    # Hard-coded representation of the table that appears in the disclosure.
    # We only encode the portions that are necessary for the computation.
    # Values are in US$ millions.
    table = {
        2001: {
            'total_other_unrealized_comprehensive_income': 70  # $ 70
        },
        2000: {
            'total_other_unrealized_comprehensive_income': -1  # $ -1
        }
    }

    # Net change = 2001 ending balance minus 2000 ending balance
    net_change = table[2001]['total_other_unrealized_comprehensive_income'] - table[2000]['total_other_unrealized_comprehensive_income']

    # Expected to be 71 (70 - (-1) = 71)
    with open(args.output, 'w') as f_out:
        f_out.write(str(net_change))

if __name__ == '__main__':
    main()