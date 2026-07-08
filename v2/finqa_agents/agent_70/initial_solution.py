import argparse
import re

# The raw table string extracted from the scenario description.
TABLE_RAW = """
||december 312008|december 312009|december 312010|december 312011|december 312012|december 312013|
|-|-|-|-|-|-|-|
|disca|$ 100.00|$ 216.60|$ 294.49|$ 289.34|$ 448.31|$ 638.56|
|discb|$ 100.00|$ 207.32|$ 287.71|$ 277.03|$ 416.52|$ 602.08|
|disck|$ 100.00|$ 198.06|$ 274.01|$ 281.55|$ 436.89|$ 626.29|
|s&p 500|$ 100.00|$ 123.45|$ 139.23|$ 139.23|$ 157.90|$ 204.63|
|peer group|$ 100.00|$ 151.63|$ 181.00|$ 208.91|$ 286.74|$ 454.87|
"""

def parse_table(raw: str):
    """Parses the markdown-like table into a dict of rows mapping to list of values."""
    lines = [ln.strip() for ln in raw.strip().splitlines() if ln.strip()]
    # Skip header lines starting with || (columns names) and the separator line.
    data_lines = [ln for ln in lines if ln.startswith('|') and not ln.startswith('||') and not ln.startswith('|-')]
    table = {}
    for ln in data_lines:
        # split by '|' and remove empty first and last due to leading/trailing pipe
        parts = [p.strip() for p in ln.split('|')[1:-1]]
        if not parts:
            continue
        key = parts[0].lower()  # row identifier
        values = parts[1:]
        table[key] = values
    return table

def clean_dollar(value_str: str) -> float:
    """Converts a string like '$ 638.56' to float 638.56."""
    # remove $ and commas and spaces
    num = re.sub(r'[^0-9.\-]', '', value_str)
    return float(num)

def compute_cumulative_return(start_value: float, end_value: float) -> float:
    """Return percentage change between start and end values."""
    return (end_value - start_value) / start_value * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table = parse_table(TABLE_RAW)
    disca_values_raw = table['disca']

    # According to the question we need the five-year period ended December 31, 2013.
    # The provided table starts at December 31, 2008 (assumed t0) and ends at 2013.
    # Take the first (2008) and last (2013) values.
    start_value = clean_dollar(disca_values_raw[0])  # $100.00
    end_value = clean_dollar(disca_values_raw[-1])   # $638.56

    cumulative_pct = compute_cumulative_return(start_value, end_value)

    answer = f"{cumulative_pct:.2f}%"

    # write to output file
    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()