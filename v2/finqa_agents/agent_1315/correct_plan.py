import argparse
import math
from tools import get_metric_amount, calculate_percentage_change

def main(output_path: str):
    # Metric we are interested in
    metric_name = 'net cash provided by operating activities'

    # Retrieve values for 2013 and 2012 (in millions)
    value_2013 = get_metric_amount(2013, metric_name)
    value_2012 = get_metric_amount(2012, metric_name)

    if value_2013 is None or value_2012 is None:
        raise ValueError('Required data not found in the database.')

    # Calculate percentage change
    pct_change = calculate_percentage_change(value_2013, value_2012)

    # Round to the nearest whole percent, as the expected answer format is an integer percentage
    pct_int = int(round(pct_change))

    answer = f"{pct_int}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the file where the answer should be written')
    args = parser.parse_args()
    main(args.output)