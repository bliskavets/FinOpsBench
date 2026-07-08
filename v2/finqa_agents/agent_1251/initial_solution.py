import argparse
import re

# The scenario description including the markdown-like table taken from the statement
SCENARIO = """
does not believe are in our and our stockholders 2019 best interest .
the rights plan is intended to protect stockholders in the event of an unfair or coercive offer to acquire the company and to provide our board of directors with adequate time to evaluate unsolicited offers .
the rights plan may prevent or make takeovers or unsolicited corporate transactions with respect to our company more difficult , even if stockholders may consider such transactions favorable , possibly including transactions in which stockholders might otherwise receive a premium for their shares .
item 1b .
unresolved staff comments item 2 .
properties as of december 31 , 2016 , our significant properties used in connection with switching centers , data centers , call centers and warehouses were as follows: .

----
Table:

||approximate number|approximate size in square feet|
|-|-|-|
|switching centers|57|1400000|
|data centers|8|600000|
|call center|16|1300000|
|warehouses|16|500000|
----

as of december 31 , 2016 , we leased approximately 60000 cell sites .
as of december 31 , 2016 , we leased approximately 2000 t-mobile and metropcs retail locations , including stores and kiosks ranging in size from approximately 100 square feet to 17000 square feet .
we currently lease office space totaling approximately 950000 square feet for our corporate headquarters in bellevue , washington .
we use these offices for engineering and administrative purposes .
we also lease space throughout the u.s. , totaling approximately 1200000 square feet as of december 31 , 2016 , for use by our regional offices primarily for administrative , engineering and sales purposes .
item 3 .
legal proceedings see note 12 2013 commitments and contingencies of the notes to the consolidated financial statements included in part ii , item 8 of this form 10-k for information regarding certain legal proceedings in which we are involved .
item 4 .
mine safety disclosures part ii .
item 5 .
market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities market information our common stock is traded on the nasdaq global select market of the nasdaq stock market llc ( 201cnasdaq 201d ) under the symbol 201ctmus . 201d as of december 31 , 2016 , there were 309 registered stockholders of record of our common stock , but we estimate the total number of stockholders to be much higher as a number of our shares are held by brokers or dealers for their customers in street name. .
"""

def extract_table_section(text: str) -> str:
    """Returns only the part between the two ---- separators (the part that contains the markdown table)."""
    sections = text.split('----')
    if len(sections) < 3:
        return ''
    # the table is expected to be the part between the first and the second separator after the explanatory lines
    # sections will be ['', '\nTable:\n\n||approx...', ''] or similar
    # find the section that contains '|-' which indicates header separator
    for part in sections:
        if '|-|-' in part or '|-|-|-|' in part:
            return part
    return ''

def parse_size_from_row(row_line: str) -> int:
    """Extracts the integer that represents square feet from a markdown row line."""
    # Row format example: |switching centers|57|1400000|
    parts = row_line.strip().strip('|').split('|')
    if len(parts) < 3:
        return 0
    size_str = parts[2].strip()
    # Remove commas just in case and extract digits
    digits_only = re.sub(r'[^0-9]', '', size_str)
    return int(digits_only) if digits_only else 0

def get_sizes(table_section: str):
    switch_sqft = None
    call_sqft = None
    for line in table_section.splitlines():
        lower = line.lower()
        if lower.startswith('|switching centers'):
            switch_sqft = parse_size_from_row(line)
        elif lower.startswith('|call center'):
            call_sqft = parse_size_from_row(line)
    return switch_sqft, call_sqft

def compute_ratio(call_sqft: int, switch_sqft: int) -> float:
    if switch_sqft == 0:
        raise ValueError("Switching square feet value cannot be zero")
    return call_sqft / switch_sqft

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_section = extract_table_section(SCENARIO)
    switch_sqft, call_sqft = get_sizes(table_section)

    ratio = compute_ratio(call_sqft, switch_sqft)
    # Round to 2 decimal places as in the expected answer
    answer = f"{ratio:.2f}"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()