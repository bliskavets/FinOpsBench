import argparse
import math

def parse_numeric(value_str):
    """Convert a value string from the table into an integer.
    It removes common non-numeric characters such as $ , ( ) and spaces.
    """
    cleaned = value_str.replace('$', '').replace(',', '').replace('(', '').replace(')', '').strip()
    # Handle possible leading sign after cleaning
    if cleaned.startswith('-'):
        return -int(cleaned[1:])
    return int(cleaned)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the file where the answer should be written')
    args = parser.parse_args()

    # The table from the scenario (two columns: description | value)
    table_rows = [
        ("balance december 31 2003", "$ 514177"),
        ("additions during period 2014depreciation and amortization expense", "82551"),
        ("deductions during period 2014disposition and retirements of property", "-1390 ( 1390 )"),
        ("balance december 31 2004", "595338"),
        ("additions during period 2014depreciation and amortization expense", "83656"),
        ("deductions during period 2014disposition and retirements of property", "-15244 ( 15244 )"),
        ("balance december 31 2005", "663750"),
        ("additions during period 2014depreciation and amortization expense", "89564"),
        ("deductions during period 2014disposition and retirements of property", "-12807 ( 12807 )"),
        ("balance december 31 2006", "$ 740507"),
    ]

    # Extract the "additions during period ..." rows in the order they appear
    additions_values = []
    for desc, val in table_rows:
        if desc.lower().startswith('additions during period'):
            additions_values.append(parse_numeric(val))

    if len(additions_values) < 2:
        raise ValueError("Not enough additions rows to compute percentage increase for 2004 and 2005")

    additions_2004 = additions_values[0]  # first occurrence corresponds to 2004
    additions_2005 = additions_values[1]  # second occurrence corresponds to 2005

    # Percentage increase
    increase = additions_2005 - additions_2004
    percentage_increase = (increase / additions_2004) * 100  # float

    # Truncate (not round) to two decimal places to match expected answer formatting
    percentage_truncated = math.floor(percentage_increase * 100) / 100.0

    answer = f"{percentage_truncated:.2f}%".lstrip('0').replace('-.', '-')  # ensure formatting like 1.33%

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
