import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

def parse_table(table_str):
    """Parse the markdown table into a dict mapping row label to amount (int)."""
    rows = {}
    # Match lines like |2020|48000|
    for line in table_str.splitlines():
        if not line.strip().startswith('|'):
            continue
        parts = [p.strip() for p in line.strip().strip('|').split('|')]
        if len(parts) < 2:
            continue
        label, amount_raw = parts[0], parts[1]
        # remove $ , ( ) and spaces
        amount_clean = re.sub(r'[\$,() ]', '', amount_raw)
        if amount_clean == '':
            continue
        # Some rows may contain non-numeric like 'total minimum lease payments'
        if re.match(r'^-?\d+$', amount_clean):
            rows[label.lower()] = int(amount_clean)
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table = """
|2016|$ 76676|
|-|-|
|2017|75874|
|2018|75849|
|2019|50320|
|2020|48000|
|thereafter|64000|
|total minimum lease payments|390719|
|less : amount representing lease of the orbital location and estimated executory costs ( primarily insurance and maintenance ) including profit thereon included in total minimum lease payments|-186742 ( 186742 )|
|net minimum lease payments|203977|
|less : amount representing interest|-37485 ( 37485 )|
|present value of net minimum lease payments|166492|
|less : current portion|-30849 ( 30849 )|
|long-term portion of capital lease obligations|$ 135643|
"""

    data = parse_table(table)
    # Fetch needed numbers
    payment_2020 = data.get('2020')
    total_min_payments = data.get('total minimum lease payments')

    if payment_2020 is None or total_min_payments is None:
        raise ValueError("Required data not found in table")

    percentage = Decimal(payment_2020) / Decimal(total_min_payments) * 100
    # Round to nearest integer for percentage representation like '12%'
    percentage_rounded = int(percentage.quantize(Decimal('1'), rounding=ROUND_HALF_UP))

    answer = f"{percentage_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()