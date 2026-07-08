import argparse
import re
import math

# The scenario description text provided.
SCENARIO_TEXT = """
sl green realty corp .
it happens here 2012 annual report 85 | 85 in april a02011 , we purchased sitq immobilier , a subsid- iary of caisse de depot et placement du quebec , or sitq 2019s , 31.5% ( 31.5 % ) economic interest in 1515 a0 broadway , thereby consoli- dating full ownership of the 1750000 a0square foot ( unaudited ) building .
the transaction valued the consolidated interests at $ 1.23 a0 billion .
this valuation was based on a negotiated sales agreement and took into consideration such factors as whether this was a distressed sale and whether a minority dis- count was warranted .
we acquired the interest subject to the $ 458.8 a0million mortgage encumbering the property .
we rec- ognized a purchase price fair value adjustment of $ 475.1 a0mil- lion upon the closing of this transaction .
this property , which we initially acquired in may a02002 , was previously accounted for as an investment in unconsolidated joint ventures .
in january a0 2011 , we purchased city investment fund , or cif 2019s , 49.9% ( 49.9 % ) a0interest in 521 a0fifth avenue , thereby assum- ing full ownership of the 460000 a0 square foot ( unaudited ) building .
the transaction valued the consolidated interests at approximately $ 245.7 a0 million , excluding $ 4.5 a0 million of cash and other assets acquired .
we acquired the interest subject to the $ 140.0 a0 million mortgage encumbering the property .
we recognized a purchase price fair value adjust- ment of $ 13.8 a0million upon the closing of this transaction .
"""


def extract_interest_and_value(text: str):
    """Extract the percentage interest acquired and the total valuation (in million USD)
    related to 521 Fifth Avenue from the scenario description.
    Returns (interest_fraction, total_value_million)
    """

    # Regex that captures the percentage just before the words "interest in 521 a0fifth avenue".
    interest_pattern = r"([0-9]{1,3}\.[0-9]+)\s*%[^\n]*?521 a0fifth avenue"
    interest_match = re.search(interest_pattern, text, flags=re.IGNORECASE)
    if not interest_match:
        raise ValueError("Could not find interest percentage for 521 Fifth Avenue in the text.")
    interest_percent = float(interest_match.group(1))

    # Regex that locates the valuation sentence related to the same property.
    value_pattern = r"521 a0fifth avenue[\s\S]*?valued the consolidated interests at approximately \$\s*([0-9]{1,3}\.[0-9]+)\s*a0\s*million"
    value_match = re.search(value_pattern, text, flags=re.IGNORECASE)
    if not value_match:
        raise ValueError("Could not find valuation figure for 521 Fifth Avenue in the text.")
    value_million = float(value_match.group(1))

    return interest_percent / 100.0, value_million


def compute_company_share():
    """Compute the company's share of the value of the 521 Fifth Avenue acquisition.
    Returns the share in whole dollars as an integer.
    """
    interest_fraction, total_value_million = extract_interest_and_value(SCENARIO_TEXT)
    share_dollars = interest_fraction * total_value_million * 1_000_000  # convert million to dollars
    # Round to nearest dollar to avoid floating point artefacts
    return int(round(share_dollars))


def main():
    parser = argparse.ArgumentParser(description="Compute company's share of 521 Fifth Avenue acquisition value.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    answer = str(compute_company_share())

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
