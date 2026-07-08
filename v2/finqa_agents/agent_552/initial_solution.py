import argparse, re, json, math, sys

def parse_number(text):
    """Convert a string like "$ 24,837" or "4761" or "-509 ( 509 )" to a float."""
    # Remove dollar signs, commas, parentheses and extra spaces
    clean = re.sub(r'[\$,()]', '', text)
    clean = clean.replace(" ", "")
    if clean == '':
        return 0.0
    try:
        return float(clean)
    except ValueError:
        # If still cannot parse, return 0
        return 0.0

def extract_values(table_str):
    lines = [line.strip() for line in table_str.split('\n') if line.strip().startswith('|')]
    values_2016 = {}
    for line in lines:
        # skip delimiter rows (e.g., |-|-|-|)
        if set(line.replace('|', '').strip()) == {'-'}:
            continue
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 3:
            continue
        item_name, val_2016, _ = parts[0], parts[1], parts[2]
        values_2016[item_name.lower()] = parse_number(val_2016)
    return values_2016


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Embed the table as provided in the scenario description
    table = """
|$ in millions|as of december 2016|as of december 2015|
|-|-|-|
|corporate loans|$ 24837|$ 20740|
|loans to private wealth management clients|13828|13961|
|loans backed by commercial real estate|4761|5271|
|loans backed by residential real estate|3865|2316|
|other loans|2890|3533|
|total loans receivable gross|50181|45821|
|allowance for loan losses|-509 ( 509 )|-414 ( 414 )|
|total loans receivable|$ 49672|$ 45407|
"""

    values = extract_values(table)

    commercial_real_estate = values.get('loans backed by commercial real estate', None)
    total_loans_gross = values.get('total loans receivable gross', None)

    if commercial_real_estate is None or total_loans_gross is None or total_loans_gross == 0:
        raise ValueError('Required values not found in the table data.')

    percentage = (commercial_real_estate / total_loans_gross) * 100
    # Round to nearest whole percent as in financial reporting
    result_percent = int(round(percentage))
    answer = f"{result_percent}%"

    # Write answer to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
