import argparse
import re

SCENARIO = """
entergy louisiana , llc and subsidiaries management 2019s financial discussion and analysis plan to spin off the utility 2019s transmission business see the 201cplan to spin off the utility 2019s transmission business 201d section of entergy corporation and subsidiaries management 2019s financial discussion and analysis for a discussion of this matter , including the planned retirement of debt and preferred securities .
results of operations net income 2011 compared to 2010 net income increased $ 242.5 million primarily due to a settlement with the irs related to the mark-to-market income tax treatment of power purchase contracts , which resulted in a $ 422 million income tax benefit .
the net income effect was partially offset by a $ 199 million regulatory charge , which reduced net revenue , because a portion of the benefit will be shared with customers .
see note 3 to the financial statements for additional discussion of the settlement and benefit sharing .
2010 compared to 2009 net income decreased slightly by $ 1.4 million primarily due to higher other operation and maintenance expenses , a higher effective income tax rate , and higher interest expense , almost entirely offset by higher net revenue .
net revenue 2011 compared to 2010 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges ( credits ) .
following is an analysis of the change in net revenue comparing 2011 to 2010 .
amount ( in millions ) .
"""

TABLE_MD = """
||amount ( in millions )|
|-|-|
|2010 net revenue|$ 1043.7|
|mark-to-market tax settlement sharing|-195.9 ( 195.9 )|
|retail electric price|32.5|
|volume/weather|11.6|
|other|-5.7 ( 5.7 )|
|2011 net revenue|$ 886.2|
"""

def extract_value(label, md_table):
    """Extract numeric value that corresponds to the given label from a markdown table string."""
    pattern = rf"\|\s*{re.escape(label)}\s*\|([^|]+)\|"
    match = re.search(pattern, md_table, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Label '{label}' not found in table")
    raw_val = match.group(1)
    # strip currency symbol $, parentheses and spaces
    # we only need the first number that appears
    number_match = re.search(r"-?\d+\.?\d*", raw_val.replace(",", ""))
    if not number_match:
        raise ValueError(f"No numeric value found for label '{label}'")
    return float(number_match.group(0))

def compute_percent_change(old, new):
    return abs(new - old) / old * 100

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    revenue_2010 = extract_value('2010 net revenue', TABLE_MD)
    revenue_2011 = extract_value('2011 net revenue', TABLE_MD)

    percent_change = compute_percent_change(revenue_2010, revenue_2011)
    # round to one decimal as in expected answer
    answer = f"{percent_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()