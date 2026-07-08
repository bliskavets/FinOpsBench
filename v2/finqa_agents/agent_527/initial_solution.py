import re, argparse, json, sys, math

def extract_numbers_from_row(row_text):
    """Given a table row text, extract all numbers as ints removing $ , and spaces"""
    # Remove commas and $ and spaces around numbers
    cleaned = re.sub(r'[\$,]', '', row_text)
    # Now find sequences of digits
    nums = re.findall(r'\d+', cleaned)
    return [int(n) for n in nums]


def compute_percentage_change(new_value, old_value):
    change = (new_value - old_value) / old_value * 100
    # round to one decimal place to match 2.0%
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text containing the table. In a real setting this would be provided
    scenario_text = """
|( in millions )|december 31 2017|december 31 2016|december 31 2017|2016|
|client deposits|$ 180149|$ 176693|$ 158996|$ 156029|
|wholesale cds|4747|10470|4812|14456|
|total deposits|$ 184896|$ 187163|$ 163808|$ 170485|
"""

    # Find the line containing 'client deposits'
    for line in scenario_text.split('\n'):
        if 'client deposits' in line.lower():
            client_row = line
            break
    else:
        raise ValueError('Client deposits row not found')

    numbers = extract_numbers_from_row(client_row)
    # The first two numbers correspond to the two most recent years (2018 and 2017)
    if len(numbers) < 2:
        raise ValueError('Not enough numeric data in client deposits row')

    value_2018, value_2017 = numbers[0], numbers[1]

    pct_change = compute_percentage_change(value_2018, value_2017)

    answer = f"{pct_change}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()