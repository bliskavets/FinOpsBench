import re, argparse, json, textwrap, sys

description = textwrap.dedent("""
uncertain tax positions the following is a reconciliation of the company's beginning and ending amount of uncertain tax positions ( in millions ) : .

----
Table:

||2015|2014|
|-|-|-|
|balance at january 1|$ 191|$ 164|
|additions based on tax positions related to the current year|31|31|
|additions for tax positions of prior years|53|10|
|reductions for tax positions of prior years|-18 ( 18 )|-6 ( 6 )|
|settlements|-32 ( 32 )|2014|
|business combinations|2014|5|
|lapse of statute of limitations|-5 ( 5 )|-11 ( 11 )|
|foreign currency translation|-2 ( 2 )|-2 ( 2 )|
|balance at december 31|$ 218|$ 191|
----
""")

# Pattern helpers
row_pattern = re.compile(r"\|([^|]+)\|([^|]+)\|([^|]+)\|")

def extract_value(row_name: str) -> float:
    """Extract the numeric value (in millions) for the given row in 2015 column."""
    for line in description.splitlines():
        m = row_pattern.match(line.strip())
        if m:
            name, val2015, _ = m.groups()
            if name.strip().lower() == row_name:
                # remove $ commas etc.
                num_match = re.search(r"[-\d,.]+", val2015)
                if num_match:
                    num_str = num_match.group(0).replace(',', '')
                    return float(num_str)
    raise ValueError(f"Row '{row_name}' not found")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Extract beginning and ending balances for 2015
    start_balance = extract_value('balance at january 1')
    end_balance = extract_value('balance at december 31')

    # Calculate percentage change
    pct_change = (end_balance - start_balance) / start_balance * 100
    # Round to one decimal place as shown in the expected answer
    answer = f"{pct_change:.1f}%"

    # Write answer
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()