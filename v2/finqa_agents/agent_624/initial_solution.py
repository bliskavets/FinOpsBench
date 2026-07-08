import argparse
import re

# Scenario and table as provided in the description (only the table section is needed for the calculation)
SCENARIO_TABLE = """
|( millions )|2012|2011|
|-|-|-|
|foreign currency exchange contracts|$ 570|$ 1265|
|interest rate contracts|2150|600|
|commodity contracts|136|175|
|total|$ 2856|$ 2040|
"""

def parse_notional_amounts(table_markdown: str):
    """Parse the markdown table and return a mapping {category: value_2012}"""
    rows = [r.strip() for r in table_markdown.strip().split('\n') if r.strip()]
    data_rows = [r for r in rows if r.startswith('|') and not r.startswith('|( millions )') and not r.startswith('|-|')]

    amounts = {}
    for row in data_rows:
        # Split by '|' and strip whitespace
        parts = [p.strip() for p in row.strip('|').split('|')]
        if len(parts) < 3:
            continue  # malformed
        category, val_2012, _ = parts[:3]
        # Remove any non-digit / non-dot characters
        val_clean = re.sub(r'[^0-9.]', '', val_2012)
        if val_clean == '':
            continue
        amounts[category.lower()] = float(val_clean)
    return amounts


def compute_interest_rate_percentage(amounts: dict) -> float:
    total = amounts.get('total')
    interest = amounts.get('interest rate contracts')
    if total is None or interest is None:
        raise ValueError("Required data missing in the table")
    return (interest / total) * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    amounts_2012 = parse_notional_amounts(SCENARIO_TABLE)
    percent = compute_interest_rate_percentage(amounts_2012)

    # Round to one decimal place as shown in correct answer
    answer = f"{percent:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()