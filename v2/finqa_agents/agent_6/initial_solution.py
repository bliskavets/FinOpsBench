import argparse
import re

SCENARIO_TEXT = """
american tower corporation and subsidiaries notes to consolidated financial statements ( 3 ) consists of customer-related intangibles of approximately $ 75.0 million and network location intangibles of approximately $ 72.7 million .
 the customer-related intangibles and network location intangibles are being amortized on a straight-line basis over periods of up to 20 years .
( 4 ) the company expects that the goodwill recorded will be deductible for tax purposes .
 the goodwill was allocated to the company 2019s international rental and management segment .
 on september 12 , 2012 , the company entered into a definitive agreement to purchase up to approximately 348 additional communications sites from telef f3nica mexico .
 on september 27 , 2012 and december 14 , 2012 , the company completed the purchase of 279 and 2 communications sites , for an aggregate purchase price of $ 63.5 million ( including value added tax of $ 8.8 million ) .
 the following table summarizes the preliminary allocation of the aggregate purchase consideration paid and the amounts of assets acquired and liabilities assumed based upon their estimated fair value at the date of acquisition ( in thousands ) : preliminary purchase price allocation .

----
Table:

||preliminary purchase price allocation|
|-|-|
|current assets|$ 8763|
|non-current assets|2332|
|property and equipment|26711|
|intangible assets ( 1 )|21079|
|other non-current liabilities|-1349 ( 1349 )|
|fair value of net assets acquired|$ 57536|
|goodwill ( 2 )|5998|
----

( 1 ) consists of customer-related intangibles of approximately $ 10.7 million and network location intangibles of approximately $ 10.4 million .
 the customer-related intangibles and network location intangibles are being amortized on a straight-line basis over periods of up to 20 years .
( 2 ) the company expects that the goodwill recorded will be deductible for tax purposes .
 the goodwill was allocated to the company 2019s international rental and management segment .
 on november 16 , 2012 , the company entered into an agreement to purchase up to 198 additional communications sites from telef f3nica mexico .
 on december 14 , 2012 , the company completed the purchase of 188 communications sites , for an aggregate purchase price of $ 64.2 million ( including value added tax of $ 8.9 million ) . .
"""

def extract_amount(pattern: str, text: str) -> float:
    """Extract the first floating point number matching the given regex pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(match.group(1))

def compute_expected_amortization(scenario: str) -> float:
    # Extract the customer-related intangible amount
    cust_pattern = r"customer-related intangibles[^$]*\$\s*([0-9]+\.?[0-9]*)"
    customer_intangible = extract_amount(cust_pattern, scenario)

    # Extract the network location intangible amount
    network_pattern = r"network location intangibles[^$]*\$\s*([0-9]+\.?[0-9]*)"
    network_intangible = extract_amount(network_pattern, scenario)

    # Extract amortization period in years
    period_pattern = r"over periods of up to (\d+) years"
    years = extract_amount(period_pattern, scenario)

    total_intangibles = customer_intangible + network_intangible
    annual_expense = total_intangibles / years
    # Round to one decimal as question expects "in millions"
    return round(annual_expense, 1)

def main():
    parser = argparse.ArgumentParser(description="Compute expected annual amortization expense.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_expected_amortization(SCENARIO_TEXT)

    with open(args.output, "w") as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()
