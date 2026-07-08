import re, argparse, json, sys, math, textwrap

def extract_assets_liabilities(text):
    # Regex to capture the sentence with combined assets and liabilities
    pattern = re.compile(r"combined assets and liabilities of\s*\$\s*([\d,]+)\s*million\s*and\s*\$\s*([\d,]+)\s*million", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not find assets and liabilities in the provided text.")
    assets = int(m.group(1).replace(',', ''))
    liabilities = int(m.group(2).replace(',', ''))
    return assets, liabilities


def calculate_debt_to_asset_ratio(assets, liabilities, precision=2):
    if assets == 0:
        raise ZeroDivisionError("Assets value is zero, cannot compute ratio.")
    ratio = liabilities / assets
    # Round to desired precision similar to financial reporting (e.g., 0.18)
    return round(ratio, precision)


def main():
    parser = argparse.ArgumentParser(description="Compute combined debt-to-asset ratio for Juniperus and JCHL at Dec 31, 2008.")
    parser.add_argument('--output', required=True, help='Path where the answer should be written')
    args = parser.parse_args()

    # The scenario description provided in the prompt (without the table).
    scenario_text = textwrap.dedent("""
    considered to be the primary beneficiary of either entity and have therefore deconsolidated both entities .
    at december 31 , 2010 , we held a 36% ( 36 % ) interest in juniperus which is accounted for using the equity method of accounting .
    our potential loss at december 31 , 2010 is limited to our investment of $ 73 million in juniperus , which is recorded in investments in the consolidated statements of financial position .
    we have not provided any financing to juniperus other than previously contractually required amounts .
    juniperus and jchl had combined assets and liabilities of $ 121 million and $ 22 million , respectively , at december 31 , 2008 .
    for the year ended december 31 , 2009 , we recognized $ 36 million of pretax income from juniperus and jchl .
    we recognized $ 16 million of after-tax income , after allocating the appropriate share of net income to the non-controlling interests .
    we previously owned an 85% ( 85 % ) economic equity interest in globe re limited ( 2018 2018globe re 2019 2019 ) , a vie , which provided reinsurance coverage for a defined portfolio of property catastrophe reinsurance contracts underwritten by a third party for a limited period which ended june 1 , 2009 .
    we consolidated globe re as we were deemed to be the primary beneficiary .
    in connection with the winding up of its operations , globe re repaid its $ 100 million of short-term debt and our equity investment from available cash in 2009 .
    we recognized $ 2 million of after-tax income from globe re in 2009 , taking into account the share of net income attributable to non-controlling interests .
    globe re was fully liquidated in the third quarter of 2009 .
    review by segment general we serve clients through the following segments : 2022 risk solutions ( formerly risk and insurance brokerage services ) acts as an advisor and insurance and reinsurance broker , helping clients manage their risks , via consultation , as well as negotiation and placement of insurance risk with insurance carriers through our global distribution network .
    2022 hr solutions ( formerly consulting ) partners with organizations to solve their most complex benefits , talent and related financial challenges , and improve business performance by designing , implementing , communicating and administering a wide range of human capital , retirement , investment management , health care , compensation and talent management strategies .
    risk solutions .
    """)

    # Extract numeric values.
    assets, liabilities = extract_assets_liabilities(scenario_text)
    ratio = calculate_debt_to_asset_ratio(assets, liabilities)

    # Write the result.
    with open(args.output, 'w') as f:
        f.write(str(ratio))

if __name__ == "__main__":
    main()
