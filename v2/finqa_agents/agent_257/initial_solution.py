import re, argparse, json, sys

def extract_amount(line):
    """Extract the number in the 2008 column from a pipe-delimited table row."""
    # split by pipe and strip
    parts = [p.strip().lower() for p in line.split('|') if p.strip()]
    # parts: [row_name, 2008, 2007, 2006]
    if len(parts) < 2:
        raise ValueError(f"Cannot parse row: {line}")
    amt_str = parts[1]
    # remove $ and commas and spaces
    amt_clean = amt_str.replace('$', '').replace(',', '').strip()
    try:
        return float(amt_clean)
    except ValueError:
        # Sometimes the number could be like "$ 78.5" (space after $)
        amt_clean = amt_clean.replace(' ', '')
        return float(amt_clean)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text hard-coded (would normally be read from a file or passed in)
    SCENARIO = """
    depreciation and amortization included in operating segment profit for the years ended december 31 , 2008 , 2007 and 2006 was as follows ( in millions ) : .

    ----
    Table:

    ||2008|2007|2006|
    |-|-|-|-|
    |americas|$ 78.5|$ 66.9|$ 56.7|
    |europe|57.0|60.7|46.5|
    |asia pacific|25.6|22.7|18.7|
    |global operations and corporate functions|114.0|79.7|75.5|
    |total|$ 275.1|$ 230.0|$ 197.4|
    ----
    """

    # Find table rows of interest
    pattern = re.compile(r"\|\s*(americas|europe|asia pacific)\s*\|[^\n]+", re.IGNORECASE)
    rows = pattern.findall(SCENARIO)
    # pattern.findall returns only the captured group; we need full lines. Let's instead iterate lines.
    amounts = {}
    for line in SCENARIO.splitlines():
        if re.search(r"\|\s*americas\s*\|", line, re.IGNORECASE):
            amounts['americas'] = extract_amount(line)
        elif re.search(r"\|\s*europe\s*\|", line, re.IGNORECASE):
            amounts['europe'] = extract_amount(line)
        elif re.search(r"\|\s*asia pacific\s*\|", line, re.IGNORECASE):
            amounts['asia'] = extract_amount(line)

    # Ensure we have all numbers
    for key in ['americas', 'europe', 'asia']:
        if key not in amounts:
            raise ValueError(f"Missing amount for {key}")

    americas = amounts['americas']
    europe = amounts['europe']
    asia = amounts['asia']

    percent = americas / (europe + asia) * 100
    answer = f"{percent:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()