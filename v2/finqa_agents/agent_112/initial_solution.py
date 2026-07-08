import re, argparse, json, textwrap, sys, math, pathlib, os

def extract_liability_values(text: str):
    """Search the scenario text for the sentence that contains the total indemnification
    and repurchase liability amounts at two different dates and return them as
    floats (millions).
    
    The sentence of interest looks like:
    "at december 31 , 2011 and december 31 , 2010 , the total indemnification and repurchase liability ... totaled $ 130 million and $ 294 million , respectively"
    """
    # Lower-case the text to avoid case issues
    text_l = text.lower()

    # Regex pattern to capture "$ XXX million and $ YYY million"
    pattern = re.compile(r"total indemnification and repurchase liability[^$]*\$\s*([0-9,.]+)\s*million[^$]*\$\s*([0-9,.]+)\s*million")
    match = pattern.search(text_l)
    if not match:
        raise ValueError("Could not locate liability numbers in the scenario text")

    val_2011 = float(match.group(1).replace(',', ''))
    val_2010 = float(match.group(2).replace(',', ''))
    return val_2011, val_2010

SCENARIO_TEXT = textwrap.dedent(
    """
    agreements associated with the agency securitizations , most sale agreements do not provide for penalties or other remedies if we do not respond timely to investor indemnification or repurchase requests .
    origination and sale of residential mortgages is an ongoing business activity and , accordingly , management continually assesses the need to recognize indemnification and repurchase liabilities pursuant to the associated investor sale agreements .
    we establish indemnification and repurchase liabilities for estimated losses on sold first and second-lien mortgages and home equity loans/lines for which indemnification is expected to be provided or for loans that are expected to be repurchased .
    for the first and second-lien mortgage sold portfolio , we have established an indemnification and repurchase liability pursuant to investor sale agreements based on claims made and our estimate of future claims on a loan by loan basis .
    these relate primarily to loans originated during 2006-2008 .
    for the home equity loans/lines sold portfolio , we have established indemnification and repurchase liabilities based upon this same methodology for loans sold during 2005-2007 .
    indemnification and repurchase liabilities are initially recognized when loans are sold to investors and are subsequently evaluated by management .
    initial recognition and subsequent adjustments to the indemnification and repurchase liability for the sold residential mortgage portfolio are recognized in residential mortgage revenue on the consolidated income statement .
    since pnc is no longer engaged in the brokered home equity lending business , only subsequent adjustments are recognized to the home equity loans/lines indemnification and repurchase liability .
    these adjustments are recognized in other noninterest income on the consolidated income statement .
    management 2019s subsequent evaluation of these indemnification and repurchase liabilities is based upon trends in indemnification and repurchase requests , actual loss experience , risks in the underlying serviced loan portfolios , and current economic conditions .
    as part of its evaluation , management considers estimated loss projections over the life of the subject loan portfolio .
    at december 31 , 2011 and december 31 , 2010 , the total indemnification and repurchase liability for estimated losses on indemnification and repurchase claims totaled $ 130 million and $ 294 million , respectively , and was included in other liabilities on the consolidated balance sheet .
    an analysis of the changes in this liability during 2011 and 2010 follows : analysis of indemnification and repurchase liability for asserted claims and unasserted claims .
    """)


def compute_ratio(val_new: float, val_old: float) -> str:
    ratio = (val_new / val_old) * 100
    # round to one decimal as in the provided answer 44.2%
    ratio_rounded = round(ratio, 1)
    # format
    return f"{ratio_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Extract 2011 and 2010 liability numbers
    liability_2011, liability_2010 = extract_liability_values(SCENARIO_TEXT)

    # Compute ratio (2011 liability as a percentage of 2010 liability)
    answer = compute_ratio(liability_2011, liability_2010)

    # Ensure directory exists
    out_path = pathlib.Path(args.output)
    if out_path.parent:
        os.makedirs(out_path.parent, exist_ok=True)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also print the answer to stdout for convenience
    print(answer)

if __name__ == "__main__":
    main()