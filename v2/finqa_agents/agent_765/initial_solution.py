import argparse
import re

def parse_number(value_str):
    """Parse numeric value from a string that might contain $, commas, parentheses, percent signs, etc."""
    # Remove dollar signs, commas, parentheses, and percentage signs
    cleaned = re.sub(r'[\$,()%]', '', value_str)
    cleaned = cleaned.strip()
    # Some values may still contain a percent sign left (edge-cases like "19.6 %"). Remove again.
    cleaned = cleaned.replace('%', '')
    # After cleaning, what's left should be a number that might be float or int
    if cleaned == '':
        raise ValueError(f"Cannot parse numeric value from '{value_str}'")
    if '.' in cleaned:
        return float(cleaned)
    return float(int(cleaned))


def main(output_path):
    # Re-create the relevant data from the scenario's table.
    # All monetary figures are expressed in millions, as stated in the scenario description.
    table_rows = [
        {
            'year': 2018,
            'gallons': '4447',
            'avg_price_per_gallon': '$ 2.23',
            'fuel_expense': '$ 9896',
            'fuel_percent_oper_exp': '23.6% ( 23.6 % )'
        },
        {
            'year': 2017,
            'gallons': '4352',
            'avg_price_per_gallon': '1.73',
            'fuel_expense': '7510',
            'fuel_percent_oper_exp': '19.6% ( 19.6 % )'
        },
        {
            'year': 2016,
            'gallons': '4347',
            'avg_price_per_gallon': '1.42',
            'fuel_expense': '6180',
            'fuel_percent_oper_exp': '17.6% ( 17.6 % )'
        },
    ]

    # Step 1: find the 2017 row
    row_2017 = next(r for r in table_rows if r['year'] == 2017)

    # Step 2: parse the numeric values
    fuel_expense_millions = parse_number(row_2017['fuel_expense'])  # already in millions

    percent_str = row_2017['fuel_percent_oper_exp']
    # The string might have two copies of the percentage; take the first occurrence of a number followed by '%'
    percent_match = re.search(r'([0-9]+\.?[0-9]*)\s*%', percent_str)
    if not percent_match:
        raise ValueError("Could not find percentage value in the 2017 row")
    fuel_percent = float(percent_match.group(1))  # e.g., 19.6

    # Step 3: compute total operating expenses: fuel_expense = percent * total_expenses
    total_oper_exp_millions = fuel_expense_millions / (fuel_percent / 100.0)

    # Round to nearest whole million as financial statements typically do
    total_oper_exp_millions_rounded = int(round(total_oper_exp_millions))

    # Prepare answer as string ending with newline as in the provided correct answer
    answer = f"{total_oper_exp_millions_rounded}\n"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute total operating expenses for 2017 from scenario table.")
    parser.add_argument('--output', required=True, help='Path where the answer will be written.')
    args = parser.parse_args()

    main(args.output)