import argparse, re, json, math, textwrap, sys, os

def extract_table_numbers(scenario_text):
    """Extract the numbers for the row 'net cash provided by operating activities' for 2011 and 2012"""
    # find the section between Table markers if any
    # We'll simply search for the row using regex
    pattern = re.compile(r"net cash provided by operating activities\|([^\n]+)")
    match = pattern.search(scenario_text.lower())
    if not match:
        raise ValueError("Could not find the target row in the scenario text")
    # after the pipe we have for 2013,2012,2011 columns separated by '|'
    row_after = match.group(1)  # includes 2013 value and maybe more but we captured only until end of line
    # Actually our regex captured until newline, but we need whole row maybe truncated because of columns. Let's capture entire line.

    # Let's instead read lines and detect start of row then process splitting by '|'
    values_2011 = values_2012 = None
    for line in scenario_text.splitlines():
        if 'net cash provided by operating activities' in line.lower():
            # remove leading and trailing spaces
            parts = [p.strip() for p in line.split('|')]
            # Format: ['', 'net cash provided by operating activities', '$ 20776', '$ 18884', '$ 20963']
            # We want positions for 2013,2012,2011 maybe shifting; We'll look from end
            numeric_parts = []
            for p in parts:
                # try to extract number with optional $ and parentheses/comma
                num_match = re.search(r'[-\$\( ]*([\-]?\d+[\d,]*)', p)
                if num_match:
                    num_str = num_match.group(1).replace(',', '')
                    try:
                        numeric_parts.append(int(num_str))
                    except ValueError:
                        pass
            # Should have 3 ints 20776 18884 20963
            if len(numeric_parts) >= 3:
                v2013, v2012, v2011 = numeric_parts[:3]
                values_2012, values_2011 = v2012, v2011
                break
    if values_2012 is None or values_2011 is None:
        raise ValueError("Could not parse 2011/2012 values")
    return values_2011, values_2012

def calculate_percentage_change(old, new):
    change = (new - old) / old * 100
    return change

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text embedded (would normally be read from a file or input)
    scenario_text = textwrap.dedent("""
    in summary , our cash flows for each period were as follows: .

    ----
    Table:

    |( in millions )|2013|2012|2011|
    |-| -| -| -|
    |net cash provided by operating activities|$ 20776|$ 18884|$ 20963|
    |net cash used for investing activities|-18073 ( 18073 )|-14060 ( 14060 )|-10301 ( 10301 )|
    |net cash used for financing activities|-5498 ( 5498 )|-1408 ( 1408 )|-11100 ( 11100 )|
    |effect of exchange rate fluctuations on cash and cash equivalents|-9 ( 9 )|-3 ( 3 )|5|
    |net increase ( decrease ) in cash and cash equivalents|$ -2804 ( 2804 )|$ 3413|$ -433 ( 433 )|
    ----

    operating activities cash provided by operating activities is net income adjusted for certain non-cash items and changes in certain assets and liabilities .
    """)

    v2011, v2012 = extract_table_numbers(scenario_text)
    pct_change = calculate_percentage_change(v2011, v2012)
    pct_change_rounded = int(round(pct_change))

    answer = f"{pct_change_rounded}%" if pct_change_rounded < 0 else f"+{pct_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()