import argparse, re, math, sys, json, os

def extract_numbers_from_table(text):
    """Parse simple pipe-separated table and return dict of {key: value} where value is float"""
    lines = [ln.strip() for ln in text.splitlines()]
    # only consider lines that look like table rows with two or more pipes
    table_rows = [ln for ln in lines if ln.count('|') >= 2]
    data = {}
    for row in table_rows:
        # remove initial and trailing pipes if any, then split
        cells = [c.strip() for c in row.strip('|').split('|')]
        if len(cells) < 2:
            continue
        key = cells[0].lower()
        val_str = cells[1]
        # remove currency symbols, commas, parentheses, spaces
        val_clean = re.sub(r'[^0-9\.-]', '', val_str)
        if val_clean == '' or val_clean == '-':
            continue
        try:
            value = float(val_clean)
        except ValueError:
            continue
        data[key] = value
    return data

SCENARIO_TEXT = """
synopsys , inc .
notes to consolidated financial statements 2014continued acquisition of magma design automation , inc .
( magma ) on february 22 , 2012 , the company acquired all outstanding shares of magma , a chip design software provider , at a per-share price of $ 7.35 .
additionally , the company assumed unvested restricted stock units ( rsus ) and stock options , collectively called 201cequity awards . 201d the aggregate purchase price was approximately $ 550.2 million .
this acquisition enables the company to more rapidly meet the needs of leading-edge semiconductor designers for more sophisticated design tools .
as of october 31 , 2012 , the total purchase consideration and the preliminary purchase price allocation were as follows: .

----
Table:

||( in thousands )|
|-|-|
|cash paid|$ 543437|
|fair value of assumed equity awards allocated to purchase consideration|6797|
|total purchase consideration|$ 550234|
|goodwill|316263|
|identifiable intangibles assets acquired|184300|
|cash and other assets acquired|116265|
|debt and liabilities assumed|-66594 ( 66594 )|
|total purchase allocation|$ 550234|
----

goodwill of $ 316.3 million , which is not deductible for tax purposes , primarily resulted from the company 2019s expectation of sales growth and cost synergies from the integration of magma 2019s technology and operations with the company 2019s technology and operations .
identifiable intangible assets , consisting primarily of technology , customer relationships , backlog and trademarks , were valued using the income method , and are being amortized over three to ten years .
acquisition-related costs directly attributable to the business combination totaling $ 33.5 million for fiscal 2012 were expensed as incurred in the consolidated statements of operations and consist primarily of employee separation costs , contract terminations , professional services , and facilities closure costs .
fair value of equity awards assumed .
"""

def compute_goodwill_percentage(text):
    data = extract_numbers_from_table(text)
    # keys in lowercase already
    if 'goodwill' not in data:
        raise ValueError('Goodwill not found in table')
    # total purchase allocation or consideration? We need allocation row.
    total_key_candidates = ['total purchase allocation', 'total purchase consideration', 'total purchase_alloc']
    total_val = None
    for k in total_key_candidates:
        if k in data:
            total_val = data[k]
            break
    if total_val is None:
        raise ValueError('Total purchase allocation not found in table')
    goodwill = data['goodwill']
    percentage = (goodwill / total_val) * 100.0
    # round to nearest integer per question context
    percentage_rounded = int(round(percentage))
    return f"{percentage_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute goodwill percentage of total purchase allocation.")
    parser.add_argument("--output", required=True, help="Path to output file for the answer.")
    args = parser.parse_args()

    answer = compute_goodwill_percentage(SCENARIO_TEXT)

    # write to output
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
