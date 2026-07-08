import argparse
import re

def parse_segment_income(table_text: str):
    """Parse the segment income values for 2018 and 2017 from the markdown table."""
    lines = [l.strip() for l in table_text.strip().splitlines() if l.strip()]
    seg_line = None
    for line in lines:
        # the row starts with |segment income|
        if line.lower().startswith('|segment income'):
            seg_line = line
            break
    if seg_line is None:
        raise ValueError('Segment income row not found in the table text.')

    # split by '|' and discard empty first and/or last if present
    parts = [p.strip() for p in seg_line.split('|') if p.strip()]
    # parts expected: ['segment income', '$ 1685.0', '$ 1193.5', '$ 1226.2']
    if len(parts) < 4:
        raise ValueError('Unexpected segment income row format.')

    # extract numbers for 2018 and 2017 (positions 1 and 2)
    def to_float(s):
        return float(re.sub(r'[^0-9.]+', '', s))

    income_2018 = to_float(parts[1])
    income_2017 = to_float(parts[2])
    return income_2018, income_2017


def compute_percentage_increase(new: float, old: float, decimals: int = 1):
    if old == 0:
        raise ZeroDivisionError('Old value is zero, cannot compute percentage change.')
    pct = (new - old) / old * 100
    return round(pct, decimals)


def main(output_path: str):
    # The markdown table extracted from the scenario description
    table_text = """
|( in millions )|year ended september 30 , 2018|year ended september 30 , 2017|year ended september 30 , 2016|
|-|-|-|-|
|net sales|$ 16285.1|$ 14859.7|$ 14171.8|
|segment income|$ 1685.0|$ 1193.5|$ 1226.2|
"""

    income_2018, income_2017 = parse_segment_income(table_text)
    pct_increase = compute_percentage_increase(income_2018, income_2017)

    answer = f"{pct_increase}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initial solution for segment income percentage increase.')
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
