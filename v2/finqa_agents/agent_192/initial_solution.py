import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute mathematical range for foreign currency translation adjustments (2013, 2014)")
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written')
    args = parser.parse_args()

    # Values extracted from the table found in the scenario description.
    # The "foreign currency translation adjustment" figures are expressed in thousands.
    # 2014 value is -26,074; 2013 value is 9,246.
    adjustments = {
        '2014': -26074,
        '2013': 9246
    }

    # Mathematical range = max - min
    value_range = max(adjustments.values()) - min(adjustments.values())

    # According to the problem statement, the answer should be presented as a plain integer (not thousands).
    answer = str(value_range)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()