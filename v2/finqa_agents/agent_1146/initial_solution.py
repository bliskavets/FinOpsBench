import argparse
import re

SCENARIO_TABLE = """
|( dollars in millions ) contractual obligations|( dollars in millions ) total|( dollars in millions ) less than1 year|( dollars in millions ) 1 - 2years|( dollars in millions ) 3 - 5years|more than5 years|
|-|-|-|-|-|-|
|long-term debt|$ 323.6|$ 7.2|$ 7.2|$ 202.9|$ 106.3|
|fixed rate interest|38.6|4.6|8.1|7.2|18.7|
|operating leases|37.4|19.5|7.9|4.2|5.8|
|purchase obligations|150.8|141.4|5.8|3.6|2014|
|pension and post-retirement obligations|66.0|0.9|9.5|8.6|47.0|
|total|$ 616.4|$ 173.6|$ 38.5|$ 226.5|$ 177.8|
"""

def parse_money(value: str) -> float:
    """Convert monetary string like "$ 323.6" or "323.6" to float 323.6"""
    value = value.strip()
    # remove dollar sign and commas
    value = value.replace('$', '').replace(',', '')
    # sometimes there might be spaces between $ and number
    value = value.strip()
    # handle any dashes or empty cells as 0
    if value in {'', '-'}:
        return 0.0
    try:
        return float(value)
    except ValueError:
        # In case the cell contains unexpected characters, extract numeric part
        match = re.search(r"[-+]?[0-9]*\.?[0-9]+", value)
        if match:
            return float(match.group())
        raise

def extract_totals(table_text: str):
    pension_total = None
    agg_total = None
    for line in table_text.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # not a table line
        # ignore header divider line with |-|
        if re.match(r"\|[-|]+\|", line):
            continue
        # Split by pipe but keep empty last cell trimmed
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 2:
            continue
        category = cells[0].lower()
        total_value = cells[1]
        if 'pension and post-retirement obligations' in category:
            pension_total = parse_money(total_value)
        elif category == 'total':
            agg_total = parse_money(total_value)
    if pension_total is None or agg_total is None:
        raise ValueError("Required rows not found in the table")
    return pension_total, agg_total

def compute_percentage(part: float, whole: float) -> str:
    percentage = round(part / whole * 100)
    return f"{percentage}%"

def main(output_path: str):
    pension_total, agg_total = extract_totals(SCENARIO_TABLE)
    answer = compute_percentage(pension_total, agg_total)
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)
