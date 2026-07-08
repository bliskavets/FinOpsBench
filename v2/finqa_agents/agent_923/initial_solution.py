import argparse
import re

SCENARIO_TEXT = """
notes to consolidated financial statements ( continued ) note 2 2014financial instruments ( continued ) are not covered by collateral , third-party flooring arrangements , or credit insurance are outstanding with the company 2019s distribution and retail channel partners .
no customer accounted for more than 10% ( 10 % ) of trade receivables as of september 24 , 2005 or september 25 , 2004 .
 the company has non-trade receivables from certain of its manufacturing vendors resulting from the sale of raw material components to these manufacturing vendors who manufacture sub-assemblies or assemble final products for the company .
these non-trade receivables , which are included in the consolidated balance sheets in other current assets , totaled $ 417 million and $ 276 million as of september 24 , 2005 and september 25 , 2004 , respectively .
"""


def extract_millions(text):
    """Return a tuple (value_2005, value_2004) in millions extracted from the paragraph
    mentioning the totals as of the two dates.
    """
    # We look for a dollar sign, a number, then 'million', then 'and', another dollar sign, number, 'million',
    # followed by 'as of september 24 , 2005 and september 25 , 2004'.
    pattern = re.compile(r"totaled\s*\$\s*([0-9]+)\s*million\s*and\s*\$\s*([0-9]+)\s*million\s*as of september 24 , 2005 and september 25 , 2004", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the non-trade receivables amounts in the scenario text.")
    val_2005, val_2004 = match.groups()
    return int(val_2005), int(val_2004)


def calculate_change(val_2005, val_2004):
    """Return the change in non-trade receivables between 2005 and 2004 (millions)."""
    return val_2005 - val_2004


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    val_2005, val_2004 = extract_millions(SCENARIO_TEXT)
    change = calculate_change(val_2005, val_2004)

    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()