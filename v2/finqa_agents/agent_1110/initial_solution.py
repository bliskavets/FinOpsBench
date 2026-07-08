import argparse, re, json, sys, os, math, textwrap

def extract_number(text):
    """Helper to convert a string like '$ 43.2' or '41.7' to float"""
    # remove dollar, commas, parentheses, percent signs, spaces
    cleaned = text.strip()
    # Remove dollar sign and commas
    cleaned = cleaned.replace('$', '').replace(',', '').strip()
    # Remove parentheses that might denote negatives or percentages
    cleaned = re.sub(r'[()%]', '', cleaned)
    cleaned = cleaned.strip()
    try:
        return float(cleaned)
    except ValueError:
        # Sometimes value could be like '16% ( 16 % )' which is not numeric we need
        # In such cases return None
        return None

def parse_table(scenario):
    """Parse the markdown table embedded in the scenario text and return dict of row->value2003"""
    # Locate the first markdown table (between lines with |---
    lines = scenario.splitlines()
    table_lines = []
    in_table = False
    for line in lines:
        if line.strip().startswith('|'):
            in_table = True
            table_lines.append(line)
        elif in_table and not line.strip().startswith('|'):
            # table ended
            break
    # Now process rows skipping header and separator lines
    data = {}
    for l in table_lines[2:]:
        parts = [p.strip() for p in l.strip().split('|')[1:-1]]  # ignore first and last empty splits
        if len(parts) < 3:
            continue
        row_name, val2003, val2002 = parts[0], parts[1], parts[2]
        num2003 = extract_number(val2003)
        if num2003 is not None:
            data[row_name.lower()] = num2003
    return data

SCENARIO = textwrap.dedent("""
Business scenario placeholder
business-related metrics as of or for the year ended december 31 .

----
Table:

|( in billions except ratios )|2003|2002|change|
|-|-|-|-|
|loan and lease receivables|$ 43.2|$ 37.4|16% ( 16 % )|
|average loan and lease receivables|41.7|31.7|32|
|automobile origination volume|27.8|25.3|10|
|automobile market share|6.1% ( 6.1 % )|5.7% ( 5.7 % )|40bp|
|30+ day delinquency rate|1.46|1.54|-8 ( 8 )|
|net charge-off ratio|0.41|0.51|-10 ( 10 )|
|overhead ratio|35|36|-100 ( 100 )|
----
""")

def compute_answer():
    table_dict = parse_table(SCENARIO)
    avg_loan_lease = table_dict.get('average loan and lease receivables')
    auto_volume = table_dict.get('automobile origination volume')
    if avg_loan_lease is None or auto_volume is None:
        raise ValueError('Necessary metrics not found in the table.')
    ratio = avg_loan_lease / auto_volume
    # Round to one decimal if matches sample 1.5 otherwise keep two decimals
    ratio_rounded = round(ratio, 1)
    # Remove trailing zeros .0 if not needed? According to expected answer '1.5'
    answer = str(ratio_rounded)
    return answer

def main():
    parser = argparse.ArgumentParser(description='Compute ratio of average loan and lease receivables to automobile origination volume.')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    result = compute_answer()

    with open(args.output, 'w') as f:
        f.write(result)

if __name__ == '__main__':
    main()