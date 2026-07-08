import argparse
import re
import csv

def parse_money(value: str) -> float:
    """Convert monetary string like "$ 1.10" or "$1.10" to float 1.10"""
    # Remove dollar sign, commas, spaces
    cleaned = value.replace('$', '').replace(',', '').strip()
    try:
        return float(cleaned)
    except ValueError:
        # In case value contains parenthesis or other characters
        cleaned = re.sub(r'[^0-9.\-]', '', cleaned)
        return float(cleaned)

def extract_table():
    """Return the dividend table as list of dicts parsed from a CSV formatted string"""
    table_text = """
paymentdate,amountper_share,totalamount_millions
2014,$ 1.10,$ 170
2015,$ 1.14,$ 170
2016,$ 1.16,$ 172
"""
    rows = []
    reader = csv.DictReader(table_text.strip().splitlines())
    for row in reader:
        rows.append({
            'paymentdate': int(row['paymentdate']),
            'amountper_share': parse_money(row['amountper_share']),
            'totalamount_millions': parse_money(row['totalamount_millions'])
        })
    return rows

def compute_issued_shares_2014(rows):
    for row in rows:
        if row['paymentdate'] == 2014:
            amount_per_share = row['amountper_share']
            total_amount = row['totalamount_millions']
            if amount_per_share == 0:
                raise ValueError('Amount per share cannot be zero.')
            shares_millions = total_amount / amount_per_share
            # The correct answer as presented is rounded to two decimal places.
            return round(shares_millions, 2)
    raise ValueError('Year 2014 not found in table.')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    rows = extract_table()
    shares_2014 = compute_issued_shares_2014(rows)

    with open(args.output, 'w') as f:
        f.write(str(shares_2014))

if __name__ == '__main__':
    main()