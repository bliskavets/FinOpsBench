import argparse
import re

def parse_balance(table_str):
    target_row = None
    for line in table_str.splitlines():
        line_clean = line.strip().lower()
        if line_clean.startswith('|balance at december 31'):
            target_row = line
            break
    if not target_row:
        raise ValueError("Balance row not found")
    # Split by '|' and strip
    parts = [p.strip() for p in target_row.split('|') if p.strip()]
    # parts structure: ["balance at december 31", "$ 348", "$ 352", "$ 364"]
    if len(parts) < 4:
        raise ValueError("Unexpected balance row format")
    # Extract numeric values for 2017, 2016, 2015; we need 2016 and 2015
    def to_int(val):
        # remove everything except digits and minus sign
        nums = re.sub(r'[^0-9\-]', '', val)
        return int(nums)
    balance_2016 = to_int(parts[2])
    balance_2015 = to_int(parts[3])
    return balance_2016, balance_2015

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Multiline string containing the table taken from the scenario description.
    table_str = """
    |december 31,|2017|2016|2015|
    |-|-|-|-|
    |balance at january 1|$ 352|$ 364|$ 384|
    |additions for current year tax positions|2014|2|2|
    |additions for tax positions of prior years|2|1|12|
    |reductions for tax positions of prior years|-5 ( 5 )|-1 ( 1 )|-7 ( 7 )|
    |effects of foreign currency translation|2014|2014|-3 ( 3 )|
    |settlements|2014|-13 ( 13 )|-17 ( 17 )|
    |lapse of statute of limitations|-1 ( 1 )|-1 ( 1 )|-7 ( 7 )|
    |balance at december 31|$ 348|$ 352|$ 364|
    """

    bal_2016, bal_2015 = parse_balance(table_str)
    net_change = bal_2016 - bal_2015  # in millions

    # The question asks: what was the net change in millions in unrecognized tax benefits from 2015 to 2016?
    result_str = str(net_change)

    with open(args.output, 'w') as f_out:
        f_out.write(result_str)

if __name__ == '__main__':
    main()