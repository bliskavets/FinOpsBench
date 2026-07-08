import argparse
import re
import sys

SCENARIO_TEXT = """
entergy louisiana , llc management's financial discussion and analysis net revenue 2008 compared to 2007 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges .
following is an analysis of the change in net revenue comparing 2008 to 2007 .
amount ( in millions ) .

----
Table:

||amount ( in millions )|
|-|-|
|2007 net revenue|$ 991.1|
|retail electric price|-17.1 ( 17.1 )|
|purchased power capacity|-12.0 ( 12.0 )|
|net wholesale revenue|-7.4 ( 7.4 )|
|other|4.6|
|2008 net revenue|$ 959.2|
----

"""

def extract_net_revenue(text: str, year: str) -> float:
    """Extract the net revenue value for the specified year from the provided text."""
    # The pattern searches for e.g. "2007 net revenue" followed by any characters and then a number
    pattern = rf"{year}\s+net\s+revenue[^0-9\-]*([-]?[0-9]+\.?[0-9]*)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find net revenue for {year} in the text.")
    # Remove possible formatting like commas
    number_str = match.group(1).replace(',', '')
    return float(number_str)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Extract 2007 and 2008 net revenues
    net_rev_2007 = extract_net_revenue(SCENARIO_TEXT, '2007')
    net_rev_2008 = extract_net_revenue(SCENARIO_TEXT, '2008')

    # Compute the net change for 2008 compared to 2007
    net_change = net_rev_2008 - net_rev_2007  # This should be -31.9

    # Format the answer as required (plain number string)
    answer = f"{net_change:.1f}" if net_change % 1 else str(int(net_change))

    # Write answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
