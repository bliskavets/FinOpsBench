import argparse
import re

def parse_table(table_str):
    """Parse the markdown like table to extract 2007 and 2008 values for total intangibles 2014 net."""
    lines = [l.strip() for l in table_str.splitlines() if l.strip()]
    # find header separator row starting with |- so skip first two lines
    data_lines = [l for l in lines if not l.startswith("|") or l.count("|")>=2]
    # Iterate lines containing row data of table (start with | but not header lines)
    for line in lines:
        if not line.startswith("|"):
            continue
        # remove leading and trailing |
        cols = [c.strip() for c in line.strip('|').split('|')]
        if len(cols) < 3:
            continue
        row_name = cols[0].lower()
        if row_name.startswith('total intangibles'):
            # remove $ and commas, parentheses
            def clean(v):
                v = v.replace('$','').replace(',','').strip()
                # remove any annotations after space
                v = v.split()[0]
                try:
                    return float(v)
                except ValueError:
                    return None
            val_2008 = clean(cols[1])
            val_2007 = clean(cols[2])
            return val_2007, val_2008
    raise ValueError('Row not found')


def compute_growth_percent(old, new):
    if old == 0:
        raise ValueError("Old value is zero, cannot compute percent change")
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Embedded table string from scenario
    table_str = """
| |2008|2007|
|-|-|-|
|goodwill|$ 1167.5|$ 745.7|
|developed product technology 2014 gross|3035.4|1767.5|
|less accumulated amortization|-346.6 ( 346.6 )|-162.6 ( 162.6 )|
|developed product technology 2014 net|2688.8|1604.9|
|other intangibles 2014 gross|243.2|142.8|
|less accumulated amortization|-45.4 ( 45.4 )|-38.0 ( 38.0 )|
|other intangibles 2014 net|197.8|104.8|
|total intangibles 2014 net|$ 4054.1|$ 2455.4|
"""
    old_val, new_val = parse_table(table_str)
    growth_pct = compute_growth_percent(old_val, new_val)
    # Round to nearest whole number as in expected answer
    growth_pct_rounded = round(growth_pct)
    answer = f"{int(growth_pct_rounded)}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()