import argparse, re, json, sys, math

def extract_numbers_from_table(text):
    # locate the table lines between Table: and '----' lines or within the block
    rows = []
    capture = False
    for line in text.splitlines():
        if line.strip().startswith('|'):
            rows.append(line.strip())
    # Identify header to find column indices for 2013 and 2012
    header = None
    for row in rows:
        parts = [p.strip() for p in row.strip('|').split('|')]
        if parts and parts[0] == '( in millions )':
            header = parts
            break
    if not header:
        raise ValueError('Header row not found')
    try:
        idx_2013 = header.index('2013')
        idx_2012 = header.index('2012')
    except ValueError:
        raise ValueError('Year columns not found')
    # Find the row for net cash provided by operating activities
    value_2013 = value_2012 = None
    for row in rows:
        parts = [p.strip() for p in row.strip('|').split('|')]
        if parts and parts[0].lower().startswith('net cash provided by operating activities'):
            # clean numeric strings
            raw_2013 = parts[idx_2013]
            raw_2012 = parts[idx_2012]
            value_2013 = cleanse_number(raw_2013)
            value_2012 = cleanse_number(raw_2012)
            break
    if value_2013 is None or value_2012 is None:
        raise ValueError('Required values not found in table')
    return value_2013, value_2012

def cleanse_number(s):
    # Remove $, commas, parentheses, spaces
    s_clean = s.replace('$', '').replace(',', '').replace('(', '').replace(')', '').strip()
    # There may be negative sign before or implicit by parentheses. Check.
    if s.strip().startswith('-') or '(' in s:
        sign = -1
    else:
        sign = 1
    # Extract digits
    digits = re.findall(r'[0-9]+', s_clean)
    if not digits:
        return 0
    num = int(''.join(digits))
    return sign * num

def compute_percentage_change(new, old):
    return (new - old) / old * 100.0

def main(output_path):
    scenario_text = """
    in summary , our cash flows for each period were as follows: .
    
    ----
    Table:
    
    |( in millions )|2013|2012|2011|
    |-|-|-|-|
    |net cash provided by operating activities|$ 20776|$ 18884|$ 20963|
    |net cash used for investing activities|-18073 ( 18073 )|-14060 ( 14060 )|-10301 ( 10301 )|
    |net cash used for financing activities|-5498 ( 5498 )|-1408 ( 1408 )|-11100 ( 11100 )|
    |effect of exchange rate fluctuations on cash and cash equivalents|-9 ( 9 )|-3 ( 3 )|5|
    |net increase ( decrease ) in cash and cash equivalents|$ -2804 ( 2804 )|$ 3413|$ -433 ( 433 )|
    ----
    
    operating activities cash provided by operating activities is net income adjusted for certain non-cash items and changes in certain assets and liabilities .
    ... (truncated for brevity)
    """
    v2013, v2012 = extract_numbers_from_table(scenario_text)
    pct_change = compute_percentage_change(v2013, v2012)
    # Round to nearest whole percentage as in answer 10%
    pct_int = int(round(pct_change))
    answer = f"{pct_int}%"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)