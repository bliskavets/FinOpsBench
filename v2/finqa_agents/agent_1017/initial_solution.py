import argparse, re, json, sys, math

def extract_value(label, text):
    """Extract the first floating number in the line that contains the given label (case-insensitive)."""
    pattern = re.compile(rf"^\s*\|?\s*{re.escape(label)}.*?([\d,.]+)\s*\|?", re.IGNORECASE | re.MULTILINE)
    m = pattern.search(text)
    if not m:
        raise ValueError(f"Could not find value for label '{label}'.")
    # Remove commas in thousands, handle possible parentheses for negatives
    num_str = m.group(1).replace(',', '')
    return float(num_str)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario text copied from the prompt (only table part would suffice but we include full for robustness)
    scenario_text = """
    icos corporation on january 29 , 2007 , we acquired all of the outstanding common stock of icos corporation ( icos ) , our partner in the lilly icos llc joint venture for the manufacture and sale of cialis for the treatment of erectile dysfunction .
    the acquisition brought the full value of cialis to us and enabled us to realize operational effi ciencies in the further development , marketing , and selling of this product .
    the aggregate cash purchase price of approximately $ 2.3 bil- lion was fi nanced through borrowings .
    the acquisition has been accounted for as a business combination under the purchase method of accounting , resulting in goodwill of $ 646.7 million .
    no portion of this goodwill was deductible for tax purposes .
    we determined the following estimated fair values for the assets acquired and liabilities assumed as of the date of acquisition .
    estimated fair value at january 29 , 2007 .

    |cash and short-term investments|$ 197.7|
    |-|-|
    |developed product technology ( cialis ) 1|1659.9|
    |tax benefit of net operating losses|404.1|
    |goodwill|646.7|
    |long-term debt assumed|-275.6 ( 275.6 )|
    |deferred taxes|-583.5 ( 583.5 )|
    |other assets and liabilities 2014 net|-32.1 ( 32.1 )|
    |acquired in-process research and development|303.5|
    |total purchase price|$ 2320.7|
    """

    tax_benefit = extract_value("tax benefit of net operating losses", scenario_text)
    total_purchase = extract_value("total purchase price", scenario_text)

    percent = round((tax_benefit / total_purchase) * 100, 1)
    answer = f"{percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()