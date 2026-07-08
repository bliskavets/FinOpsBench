import re, argparse, textwrap, sys

description = textwrap.dedent("""
entergy louisiana , llc and subsidiaries management 2019s financial discussion and analysis results of operations net income 2016 compared to 2015 net income increased $ 175.4 million primarily due to the effect of a settlement with the irs related to the 2010-2011 irs audit , which resulted in a $ 136.1 million reduction of income tax expense .
also contributing to the increase were lower other operation and maintenance expenses , higher net revenue , and higher other income .
the increase was partially offset by higher depreciation and amortization expenses , higher interest expense , and higher nuclear refueling outage expenses .
2015 compared to 2014 net income increased slightly , by $ 0.6 million , primarily due to higher net revenue and a lower effective income tax rate , offset by higher other operation and maintenance expenses , higher depreciation and amortization expenses , lower other income , and higher interest expense .
net revenue 2016 compared to 2015 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges .
following is an analysis of the change in net revenue comparing 2016 to 2015 .
amount ( in millions ) .

----
Table:

||amount ( in millions )|
|-|-|
|2015 net revenue|$ 2408.8|
|retail electric price|69.0|
|transmission equalization|-6.5 ( 6.5 )|
|volume/weather|-6.7 ( 6.7 )|
|louisiana act 55 financing savings obligation|-17.2 ( 17.2 )|
|other|-9.0 ( 9.0 )|
|2016 net revenue|$ 2438.4|
----

""")

def extract_2016_net_revenue(desc: str) -> float:
    """Find '2016 net revenue' value in the table."""
    # look for a row starting with 2016 net revenue and containing a number (with optional $ sign)
    pattern = re.compile(r"2016 net revenue\|\$?\s*([0-9,.]+)")
    m = pattern.search(desc)
    if not m:
        raise ValueError("2016 net revenue value not found")
    return float(m.group(1).replace(',', ''))

def extract_2015_vs_2014_net_income_change(desc: str) -> float:
    """Extract the $ X million change in net income between 2015 and 2014."""
    # sentence contains '2015 compared to 2014 net income increased slightly , by $ 0.6 million'
    pattern = re.compile(r"2015 compared to 2014 [^$]*\$\s*([0-9,.]+)\s+million", re.I)
    m = pattern.search(desc)
    if not m:
        raise ValueError("Net income change 2015 vs 2014 not found")
    return float(m.group(1).replace(',', ''))

def compute_hypothetical_net_revenue(desc:str) -> float:
    net_rev_2016_actual = extract_2016_net_revenue(desc)
    net_income_change_15_14 = extract_2015_vs_2014_net_income_change(desc)
    result = net_rev_2016_actual + net_income_change_15_14
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    hypothetical_rev = compute_hypothetical_net_revenue(description)
    # Round to nearest whole million as in answer format
    answer = str(int(round(hypothetical_rev)))
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
