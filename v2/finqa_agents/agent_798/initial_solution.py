import argparse, re, sys, json, textwrap

table_str = textwrap.dedent("""
||total|less than1 year|1-3 years|3-5 years|more than5 years|
|-|-|-|-|-|-|
|long-term debt ( 1 )|$ 6424582|$ 619373|$ 1248463|$ 3002931|$ 1553815|
|operating leases ( 2 )|131791|15204|28973|26504|61110|
|ship construction contracts ( 3 )|6138219|1016892|1363215|1141212|2616900|
|port facilities ( 4 )|138308|30509|43388|23316|41095|
|interest ( 5 )|947967|218150|376566|203099|150152|
|other ( 6 )|168678|54800|73653|23870|16355|
|total|$ 13949545|$ 1954928|$ 3134258|$ 4420932|$ 4439427|
""")

def parse_number(cell):
    # remove $ , commas spaces
    cleaned = cell.replace('$', '').replace(',', '').strip()
    try:
        return int(cleaned)
    except ValueError:
        # if empty
        return 0

def extract_values():
    lines = [ln for ln in table_str.split('\n') if ln.startswith('|')]
    for line in lines:
        # split by '|' and strip
        parts = [p.strip() for p in line.split('|') if p.strip()!='']
        if not parts:
            continue
        row_name = parts[0].lower()
        if row_name.startswith('long-term debt'):
            # positions: 1=total,2=less than1 year
            total_str = parts[1]
            less1_str = parts[2]
            total = parse_number(total_str)
            less1 = parse_number(less1_str)
            return total, less1
    raise ValueError('Long-term debt row not found')

def compute_balance_after_one_year():
    total, payment = extract_values()
    return total - payment

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    balance = compute_balance_after_one_year()
    # write as string
    with open(args.output, 'w') as f:
        f.write(str(balance))

if __name__ == '__main__':
    main()
