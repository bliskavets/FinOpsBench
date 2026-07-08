import argparse, re, sys, json, math

def parse_table(table_text: str):
    """Return dict row_name -> list of yearly values (2018,2017,2016) as floats."""
    rows = {}
    for line in table_text.strip().split("\n"):
        line = line.strip()
        if not line or line.startswith('|-'):
            continue
        # Expect "|name|2018|2017|2016|"
        parts = [cell.strip() for cell in line.split('|') if cell.strip()!='']
        if len(parts) != 4:
            continue  # header or malformed
        name, y2018, y2017, y2016 = parts
        def clean(x):
            x = x.replace('$','').replace(',','').replace('(','-').replace(')','').strip()
            if x == '' or x.lower()=='na':
                return None
            try:
                return float(x)
            except ValueError:
                return None
        rows[name.lower()] = [clean(y2018), clean(y2017), clean(y2016)]
    return rows

def compute_growth_2017(total_net_rev_2017: float, total_net_rev_2016: float):
    growth = (total_net_rev_2017 - total_net_rev_2016)/total_net_rev_2016 * 100
    # Round to single decimal just like sample answer 6.3%
    return round(growth,1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Manually embed the table text extracted from scenario (only the table part)
    TABLE_TEXT = """
|$ in millions|year ended december 2018|year ended december 2017|year ended december 2016|
|-|-|-|-|
|investment banking|$ 7862|$ 7371|$ 6273|
|investment management|6514|5803|5407|
|commissions and fees|3199|3051|3208|
|market making|9451|7660|9933|
|other principal transactions|5823|5913|3382|
|totalnon-interestrevenues|32849|29798|28203|
|interest income|19679|13113|9691|
|interest expense|15912|10181|7104|
|net interest income|3767|2932|2587|
|total net revenues|$ 36616|$ 32730|$ 30790|
"""

    rows = parse_table(TABLE_TEXT)
    total_row = rows.get('total net revenues')
    if not total_row or total_row[1] is None or total_row[2] is None:
        raise ValueError('Could not locate total net revenues for 2017/2016')
    total_2017 = total_row[1]
    total_2016 = total_row[2]
    growth_pct = compute_growth_2017(total_2017, total_2016)
    answer = f"{growth_pct}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()