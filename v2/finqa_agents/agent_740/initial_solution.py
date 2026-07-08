import argparse, re, sys, json, textwrap

SCENARIO = textwrap.dedent("""
operating income ( loss ) by segment is summarized below: .

----
Table:

|( in thousands )|year ended december 31 , 2016|year ended december 31 , 2015|year ended december 31 , $ change|year ended december 31 , % (  % ) change|
|-|-|-|-|-|
|north america|$ 408424|$ 460961|$ -52537 ( 52537 )|( 11.4 ) % (  % )|
|emea|11420|3122|8298|265.8|
|asia-pacific|68338|36358|31980|88.0|
|latin america|-33891 ( 33891 )|-30593 ( 30593 )|-3298 ( 3298 )|10.8|
|connected fitness|-36820 ( 36820 )|-61301 ( 61301 )|24481|39.9|
|total operating income|$ 417471|$ 408547|$ 8924|2.2% ( 2.2 % )|
----
""")


def extract_numeric(value: str) -> float:
    """Strip non-numeric chars except minus and returns float"""
    # Remove commas, dollar signs, parentheses, percentage etc.
    clean = value.strip()
    # Parentheses denote negative.
    negative = False
    if clean.startswith('(') and clean.endswith(')'):
        negative = True
        clean = clean[1:-1]
    # remove $ and commas and percentage sign
    clean = re.sub(r'[^0-9.\-]', '', clean)
    if clean == '':
        return 0.0
    num = float(clean)
    if negative:
        num = -num
    return num


def parse_table(scenario: str):
    """Return dict of segment name -> value (thousands) for 2016 and total."""
    # Find lines between the markdown table lines (those that start with '|')
    lines = [line for line in scenario.splitlines() if line.strip().startswith('|')]
    segment_values = {}
    for line in lines:
        # split by '|', ignore first and last empty due to leading and trailing '|'
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if not parts or parts[0].startswith('-'):
            continue  # header separator line
        segment = parts[0].lower()
        value_2016 = parts[1]
        segment_values[segment] = extract_numeric(value_2016)
    return segment_values


def compute_percentage(segment_values, segment_key='asia-pacific', total_key='total operating income'):
    seg_val = segment_values.get(segment_key, None)
    total_val = segment_values.get(total_key, None)
    if seg_val is None or total_val is None or total_val == 0:
        raise ValueError("Required values not found in table or total is zero.")
    pct = seg_val / total_val * 100
    # round to nearest integer as per answer (16%)
    pct_int = round(pct)
    return f"{pct_int}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    segment_values = parse_table(SCENARIO)
    answer = compute_percentage(segment_values)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()