import argparse
from tools import get_expected_return_millions, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase of the expected return from 2007 to 2008 using available tools.")
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    # 1. Retrieve the expected return amounts for 2007 and 2008 (in millions of USD)
    exp_2007 = get_expected_return_millions(2007)
    exp_2008 = get_expected_return_millions(2008)

    if exp_2007 is None or exp_2008 is None:
        raise ValueError("Missing expected return data for one of the required years (2007 or 2008).")

    # 2. Calculate the percentage change using the provided utility tool
    pct_change = calculate_percentage_change(exp_2007, exp_2008)

    # 3. Round to one decimal place, matching the format in the source disclosure
    pct_change_rounded = round(pct_change, 1)

    answer = f"{pct_change_rounded}%"

    # 4. Persist the result so the evaluation harness can read it
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()