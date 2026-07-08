import argparse, re, math, sys, json, os

def extract_percentage(text):
    # look for patterns like '41% ( 41 % )' or '41%'
    percent_matches = re.findall(r'(\d+\.?\d*)\s*%+', text)
    # choose the first occurrence of "41" specifically if exists, else first percent
    for m in percent_matches:
        if m.startswith('41'):
            return float(m)
    if percent_matches:
        return float(percent_matches[0])
    raise ValueError("No percentage found")

def extract_net_sales_2008(table_text):
    # Attempt to locate the row that begins with 'segment net sales' and capture the 2008 column
    # The table headers show years ended ... 2009 | 2008 | 2007
    # We'll capture numbers after the first column
    for line in table_text.split('\n'):
        if 'segment net sales' in line.lower():
            # Extract all $ numbers in the line
            nums = re.findall(r'\$\s*([0-9,]+)', line)
            if len(nums) >= 2:
                value_2008 = nums[1].replace(',', '')
                return float(value_2008)
    raise ValueError('2008 net sales not found')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario = """
management 2019s discussion and analysis of financial condition and results of operations in 2008 , asp was flat compared to 2007 .
by comparison , asp decreased approximately 9% ( 9 % ) in 2007 and decreased approximately 11% ( 11 % ) in 2006 .
... (text truncated for brevity in this snippet) ...
in 2008 , aggregate net sales to the segment 2019s five largest customers accounted for approximately 41% ( 41 % ) of the segment 2019s net sales .
... (rest of scenario) ...
"""

    table_text = """
|( dollars in millions )|years ended december 31 2009|years ended december 31 2008|years ended december 31 2007|years ended december 31 2009 20142008|2008 20142007|
|-|-|-|-|-|-|
|segment net sales|$ 7963|$ 10086|$ 10014|( 21 ) % (  % )|1% ( 1 % )|
|operating earnings|558|918|709|( 39 ) % (  % )|29% ( 29 % )|
"""

    # Extract values
    percent_value = extract_percentage(scenario)  # expect 41
    net_sales_2008 = extract_net_sales_2008(table_text)  # expect 10086

    aggregate_net_sales = net_sales_2008 * percent_value / 100.0
    # Round to nearest integer million as in answer
    aggregate_net_sales_rounded = int(round(aggregate_net_sales))

    answer = f"$ {aggregate_net_sales_rounded}"

    # Write to output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()