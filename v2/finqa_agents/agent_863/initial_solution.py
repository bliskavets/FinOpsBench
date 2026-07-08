import argparse
import re

# Scenario description and table string (as provided)
SCENARIO = """
notes to consolidated financial statements at december 31 , 2007 , future minimum rental payments required under operating leases for continuing operations that have initial or remaining noncancelable lease terms in excess of one year , net of sublease rental income , most of which pertain to real estate leases , are as follows : ( millions ) .

----
Table:

|2008|$ 317|
|-|-|
|2009|275|
|2010|236|
|2011|214|
|2012|191|
|later years|597|
|total minimum payments required|$ 1830|
----

aon corporation .
"""

def extract_table_dict(table_str: str):
    """Extract a mapping {year: value} from the markdown style table"""
    # Get the lines that start with '|'
    lines = [ln.strip() for ln in table_str.splitlines() if ln.strip().startswith('|')]
    data = {}
    for ln in lines:
        # split by '|', discard first and last empty
        parts = [p.strip() for p in ln.split('|')[1:-1]]
        if len(parts) != 2:
            continue
        key, val = parts
        # remove $ and commas and spaces from value
        val_clean = re.sub(r'[^0-9.]', '', val)
        if not val_clean:
            continue
        data[key.lower()] = float(val_clean)
    return data

def compute_percent_decrease(val_2008, val_2009):
    decrease = val_2008 - val_2009
    percent = (decrease / val_2008) * 100
    # Round to two decimal places like 13.25%
    return round(percent, 2)

def main(output_path):
    table_dict = extract_table_dict(SCENARIO)
    val_2008 = table_dict['2008']
    val_2009 = table_dict['2009']
    answer = f"{compute_percent_decrease(val_2008, val_2009)}%"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)