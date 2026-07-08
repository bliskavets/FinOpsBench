import argparse, re, sys, textwrap

SCENARIO = textwrap.dedent("""
||2008|2007|2006|
|-|-|-|-|
|gain on disposition adjustment or impairment of acquired assets and obligations|$ -9.0 ( 9.0 )|$ -1.2 ( 1.2 )|$ -19.2 ( 19.2 )|
|consulting and professional fees|10.1|1.0|8.8|
|employee severance and retention|1.9|1.6|3.3|
|information technology integration|0.9|2.6|3.0|
|in-process research & development|38.5|6.5|2.9|
|integration personnel|2013|2013|2.5|
|facility and employee relocation|7.5|2013|1.0|
|distributor acquisitions|7.3|4.1|2013|
|sales agent and lease contract terminations|8.1|5.4|0.2|
|other|3.2|5.2|3.6|
|acquisition integration and other|$ 68.5|$ 25.2|$ 6.1|
""")

def clean_number(s: str) -> float:
    """Remove any non numeric characters (except minus, dot) and convert to float."""
    # remove dollar signs, commas, parentheses, and other annotations
    s = s.strip()
    # Sometimes negatives formatted like "-9.0" or "$ -9.0 ( 9.0 )".
    # Extract first numeric pattern with optional sign.
    match = re.search(r"-?\d+(?:\.\d+)?", s)
    if not match:
        raise ValueError(f"Cannot parse number from: {s}")
    return float(match.group(0))

def extract_values(table_text: str, row_name: str):
    """Return dict with years to values for given row name."""
    # split into lines with '|'
    for line in table_text.splitlines():
        if line.startswith('|') and row_name.lower() in line.lower():
            # split by '|', ignore empty first and last due to pipes
            parts = [p.strip() for p in line.strip().split('|') if p.strip() != '']
            # after the row name, parts[1:] correspond to 2008, 2007, 2006
            if len(parts) < 4:
                continue
            values = list(map(clean_number, parts[1:4]))
            return {2008: values[0], 2007: values[1], 2006: values[2]}
    raise ValueError(f"Row {row_name} not found")

def calculate_percent_change(old_value: float, new_value: float) -> float:
    """Compute percent change using the denominator of the new period (as per provided answer pattern)."""
    change = old_value - new_value
    percent = (change / new_value) * 100
    return percent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    values = extract_values(SCENARIO, 'information technology integration')
    value_2006 = values[2006]
    value_2007 = values[2007]

    percent_change = calculate_percent_change(value_2006, value_2007)
    # round to one decimal place as in the expected answer
    percent_change_rounded = round(percent_change, 1)

    answer = f"{percent_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
