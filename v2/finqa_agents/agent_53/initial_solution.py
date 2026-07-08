import argparse
import re

SCENARIO_TABLE = """
|senior secured transition bonds series a:||
|tranche a-1 ( 5.51% ( 5.51 % ) ) due october 2013|$ 93500|
|tranche a-2 ( 5.79% ( 5.79 % ) ) due october 2018|121600|
|tranche a-3 ( 5.93% ( 5.93 % ) ) due june 2022|114400|
|total senior secured transition bonds|$ 329500|
"""


def clean_amount(value: str) -> int:
    """Convert a string like "$ 93,500" to an integer 93500"""
    # remove $ , commas and spaces
    cleaned = re.sub(r"[^0-9]", "", value)
    return int(cleaned) if cleaned else 0


def parse_table(table_markdown: str):
    """Parse the markdown table and return list of dicts with tranche, year, amount"""
    rows = [line.strip().strip('|') for line in table_markdown.strip().split('\n') if line.strip() and line.strip().startswith('|')]
    parsed_rows = []
    for row in rows:
        # Each row will be like "tranche a-1 ... due october 2013|$ 93500"
        parts = row.split('|')
        if len(parts) < 2:
            continue
        description, amount_str = parts[0].strip(), parts[1].strip()
        # Skip header rows
        if description.lower().startswith('senior secured') or 'total senior' in description.lower():
            # Store total separately if needed
            if 'total senior' in description.lower():
                total_amount = clean_amount(amount_str)
                parsed_rows.append({'description': 'total', 'year': None, 'amount': total_amount})
            continue
        # Extract year from description
        match_year = re.search(r'(\d{4})', description)
        year = int(match_year.group(1)) if match_year else None
        amount = clean_amount(amount_str)
        parsed_rows.append({'description': description, 'year': year, 'amount': amount})
    return parsed_rows


def calculate_portion_for_year(rows, target_year):
    total_row = next((r for r in rows if r['description'] == 'total'), None)
    if total_row is None:
        total_amount = sum(r['amount'] for r in rows if r['year'] is not None)
    else:
        total_amount = total_row['amount']

    target_amount = sum(r['amount'] for r in rows if r['year'] == target_year)

    if total_amount == 0:
        raise ValueError("Total amount is zero, cannot compute portion.")
    portion = 100 * target_amount / total_amount
    # Round to one decimal place like 34.7%
    return round(portion, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path where the answer will be written')
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TABLE)
    portion_2022 = calculate_portion_for_year(rows, 2022)
    answer = f"{portion_2022}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
