import argparse, re, statistics, sys

def extract_operating_profit(table_text: str):
    """Extract the list of operating profit values from the markdown like table."""
    profits = []
    for line in table_text.splitlines():
        if 'operating profit' in line.lower() and 'operating margins' not in line.lower():
            # remove leading/trailing | and split by |
            columns = [col.strip() for col in line.strip('|').split('|')]
            # expected format: ["operating profit", "1681", "1649", "1612"]
            # starting from index 1 are the yearly numbers
            for col in columns[1:]:
                # clean the number string (remove $, commas and spaces)
                num_str = re.sub(r'[^0-9.+-]', '', col)
                if num_str:  # skip empty
                    try:
                        profits.append(float(num_str))
                    except ValueError:
                        pass
            break  # we found the row we need
    if not profits:
        raise ValueError("Could not find operating profit values in the provided table text")
    return profits


def compute_average(values):
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    # The markdown-like table from the scenario description
    table_text = """
||2015|2014|2013|
|-|-|-|-|
|net sales|$ 15570|$ 14920|$ 14123|
|operating profit|1681|1649|1612|
|operating margins|10.8% ( 10.8 % )|11.1% ( 11.1 % )|11.4% ( 11.4 % )|
|backlog at year-end|$ 31800|$ 27600|$ 28000|
"""

    profits = extract_operating_profit(table_text)
    avg_profit = compute_average(profits)
    # round to one decimal place as in the expected answer
    avg_profit_rounded = round(avg_profit, 1)

    with open(args.output, 'w') as f:
        f.write(str(avg_profit_rounded))


if __name__ == '__main__':
    main()
