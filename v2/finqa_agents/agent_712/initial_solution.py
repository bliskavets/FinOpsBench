import argparse
import re

def extract_float(value_str: str) -> float:
    """Convert a string like '$ 20.06' or '$20.06' into float 20.06"""
    # remove dollar sign and commas and spaces
    cleaned = value_str.replace('$', '').replace(',', '').strip()
    return float(cleaned)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant data extracted from the scenario's table
    # (In a real situation we would parse the scenario text but here we hard-code the rows
    #  to demonstrate the logical computation rather than the final value.)
    table_rows = [
        {
            'quarter': 'quarterended march 312005',
            'high': '$ 18.65',
            'low': '$ 15.10'
        },
        {
            'quarter': 'quarter endedjune 302005',
            'high': '$ 18.16',
            'low': '$ 13.54'
        },
        {
            'quarter': 'quarter endedseptember 30 2005',
            'high': '$ 20.06',
            'low': '$ 15.88'
        },
        {
            'quarter': 'quarter endeddecember 312005',
            'high': '$ 19.76',
            'low': '$ 15.58'
        }
    ]

    # We are asked for the quarter ended in "september 31 , 2005" (typo in the question).
    # The table actually lists "quarter endedseptember 30 2005". We'll match on the month
    # name «september» and the year 2005.
    target_row = None
    pattern = re.compile(r'september', re.IGNORECASE)
    for row in table_rows:
        if pattern.search(row['quarter']) and '2005' in row['quarter']:
            target_row = row
            break

    if target_row is None:
        raise ValueError('Target quarter not found in the data table.')

    high_val = extract_float(target_row['high'])
    low_val = extract_float(target_row['low'])

    variance = round(high_val - low_val, 2)  # keep two decimal places as in the provided answer

    # write the answer as string
    with open(args.output, 'w') as f_out:
        f_out.write(str(variance))

if __name__ == '__main__':
    main()
