import argparse
import re

# The scenario description includes a table with cash-flow figures for 2012-2010.
# To stay generic, we embed that relevant fragment and let the script extract
# the three numbers, then compute their average.

table_text = """
|( dollars in millions )|2012|2011|2010|
|-|-|-|-|
|net cash provided by operating activities|$ 1758|$ 1595|$ 1008|
|additions to properties|-533 ( 533 )|-594 ( 594 )|-474 ( 474 )|
|cash flow|$ 1225|$ 1001|$ 534|
|year-over-year change|22.4% ( 22.4 % )|87.5% ( 87.5 % )||
"""


def extract_cash_flow_numbers(table: str):
    """Return list of cash flow numbers for 2012, 2011, 2010 in numeric form"""
    # Locate the line that starts with |cash flow|
    cash_flow_line = None
    for line in table.splitlines():
        if line.lower().startswith("|cash flow"):
            cash_flow_line = line
            break
    if not cash_flow_line:
        raise ValueError("Cash flow row not found in the table text")

    # Split the markdown row by | and strip
    parts = [p.strip() for p in cash_flow_line.strip().split('|') if p.strip()]
    # parts[0] is the row label 'cash flow'; following are 2012, 2011, 2010
    if len(parts) < 4:
        raise ValueError("Unexpected format for cash flow row")
    raw_numbers = parts[1:4]

    # remove $ , commas and any non-digit/period chars, then convert to int
    numbers = []
    for raw in raw_numbers:
        cleaned = re.sub(r'[^0-9.+-]', '', raw)  # keep digits, sign, decimal point
        if cleaned == '':
            continue
        # Treat values in millions – assume integer millions, ignore decimals
        numbers.append(float(cleaned))
    return numbers


def compute_average(values):
    if not values:
        raise ValueError("No values to average")
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer into')
    args = parser.parse_args()

    cash_flow_numbers = extract_cash_flow_numbers(table_text)
    average_cash_flow = compute_average(cash_flow_numbers)

    # The expected answer format in the example seems to be an integer (920)
    # so round if it is a whole number, else keep one decimal if needed.
    if average_cash_flow.is_integer():
        answer_str = str(int(average_cash_flow))
    else:
        answer_str = str(round(average_cash_flow, 2))

    with open(args.output, 'w') as f_out:
        f_out.write(answer_str)


if __name__ == '__main__':
    main()