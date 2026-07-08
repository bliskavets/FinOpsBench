import argparse
import re

SCENARIO = """
entergy arkansas , inc .
and subsidiaries management 2019s financial discussion and analysis results of operations net income 2016 compared to 2015 net income increased $ 92.9 million primarily due to higher net revenue and lower other operation and maintenance expenses , partially offset by a higher effective income tax rate and higher depreciation and amortization expenses .
2015 compared to 2014 net income decreased $ 47.1 million primarily due to higher other operation and maintenance expenses , partially offset by higher net revenue .
net revenue 2016 compared to 2015 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges ( credits ) .
following is an analysis of the change in net revenue comparing 2016 to 2015 .
amount ( in millions ) .

----
Table:

||amount ( in millions )|
|-|-|
|2015 net revenue|$ 1362.2|
|retail electric price|161.5|
|other|-3.2 ( 3.2 )|
|2016 net revenue|$ 1520.5|
----

the retail electric price variance is primarily due to an increase in base rates , as approved by the apsc .
the new base rates were effective february 24 , 2016 and began billing with the first billing cycle of april 2016 .
the increase includes an interim base rate adjustment surcharge , effective with the first billing cycle of april 2016 , to recover the incremental revenue requirement for the period february 24 , 2016 through march 31 , 2016 .
a significant portion of the increase is related to the purchase of power block 2 of the union power station .
see note 2 to the financial statements for further discussion of the rate case .
see note 14 to the financial statements for further discussion of the union power station purchase. .
"""

def extract_net_revenues(text: str):
    """Parse the scenario text and table to extract 2015 and 2016 net revenue values.
    Returns a tuple (net_2015, net_2016) as float in millions.
    """
    # Simple regex to find table rows for 2015 and 2016 net revenue
    # We capture numbers which may contain a dollar sign and decimals
    pattern_2015 = re.compile(r"\|\s*2015 net revenue\s*\|\s*\$?\s*([\d,.]+)")
    pattern_2016 = re.compile(r"\|\s*2016 net revenue\s*\|\s*\$?\s*([\d,.]+)")

    match_2015 = pattern_2015.search(text)
    match_2016 = pattern_2016.search(text)

    if not match_2015 or not match_2016:
        raise ValueError("Could not find net revenue figures in the provided text.")

    net_2015 = float(match_2015.group(1).replace(',', ''))
    net_2016 = float(match_2016.group(1).replace(',', ''))
    return net_2015, net_2016

def calculate_net_change(net_2015: float, net_2016: float) -> float:
    """Return net change between 2016 and 2015."""
    return round(net_2016 - net_2015, 1)  # rounding to match precision in the sample answer


def main():
    parser = argparse.ArgumentParser(description="Compute net change in net revenue during 2016 for Entergy Arkansas, Inc.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    net_2015, net_2016 = extract_net_revenues(SCENARIO)
    net_change = calculate_net_change(net_2015, net_2016)

    # Write answer as plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()
