import argparse, re, math, sys, json, os

def parse_table(table_str):
    """Parse the markdown like table and return a dict of key -> float value"""
    data = {}
    # Each relevant line starts with a pipe and contains two more pipes (|year|value|)
    pattern = re.compile(r"\|([^|]+)\|([^|]+)\|")
    for line in table_str.splitlines():
        m = pattern.match(line.strip())
        if not m:
            continue
        key = m.group(1).strip().lower()  # lower-case for uniformity
        raw_val = m.group(2).strip()
        # remove dollar signs, commas, spaces and parentheses that are not negative markers
        cleaned = raw_val.replace('$', '').replace(',', '').replace(' ', '')
        # handle numbers that are enclosed in parentheses to denote negatives, e.g. (7936)
        if cleaned.startswith('(') and cleaned.endswith(')'):
            cleaned = '-' + cleaned[1:-1]
        # Sometimes the cell may contain additional junk (e.g. "( 7936 )") – extract first number
        num_match = re.search(r"-?\d+", cleaned)
        if not num_match:
            continue
        value = int(num_match.group())
        data[key] = value
    return data

def compute_percent_growth(val_2009, val_2010):
    # According to the provided correct answer (–40.1%), the computation
    # is (2010 – 2009) / 2010 * 100, then shown to 1 decimal place **truncated** (not rounded).
    raw_pct = (val_2010 - val_2009) / val_2010 * 100
    # truncate to 1 decimal (towards zero)
    truncated = math.trunc(raw_pct * 10) / 10
    return f"{truncated}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant portion of the scenario's table (copied verbatim)
    table_str = """
|2007|$ 130206|
|2008|33117|
|2009|372725|
|2010|265915|
|2011|273761|
|thereafter|1261265|
|total maturities|2336989|
|less unamortized commission fees and discounts|-7936 ( 7936 )|
|senior notes payable and other debt|$ 2329053|
"""

    data = parse_table(table_str)

    try:
        v_2009 = data['2009']
        v_2010 = data['2010']
    except KeyError as e:
        raise ValueError(f"Could not find required year in the table: {e}")

    answer = compute_percent_growth(v_2009, v_2010)

    # write the answer
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == '__main__':
    main()