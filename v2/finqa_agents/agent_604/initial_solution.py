import argparse
import re

# The scenario description is embedded here as a raw multiline string so that
# the solution is fully self-contained and does not rely on any external files.
SCENARIO = r"""
issuer purchases of equity securities during the three months ended december 31 , 2007 , we repurchased 8895570 shares of our class a common stock for an aggregate of $ 385.1 million pursuant to the $ 1.5 billion stock repurchase program publicly announced in february 2007 , as follows : period total number of shares purchased ( 1 ) average price paid per share total number of shares purchased as part of publicly announced plans or programs approximate dollar value of shares that may yet be purchased under the plans or programs ( in millions ) .

----
Table:

|period|total number of shares purchased ( 1 )|average price paid per share|total number of shares purchased as part of publicly announced plans or programs|approximate dollar value of shares that may yet be purchased under the plans or programs ( in millions )|
|-|-|-|-|-|
|october 2007|3493426|$ 43.30|3493426|$ 449.9|
|november 2007|2891719|$ 44.16|2891719|$ 322.2|
|december 2007|2510425|$ 44.20|2510425|$ 216.2|
|total fourth quarter|8895570|$ 43.27|8895570|$ 216.2|
----

( 1 ) issuer repurchases pursuant to the $ 1.5 billion stock repurchase program publicly announced in february 2007 .
under this program , our management was authorized through february 2008 to purchase shares from time to time through open market purchases or privately negotiated transactions at prevailing prices as permitted by securities laws and other legal requirements , and subject to market conditions and other factors .
to facilitate repurchases , we typically made purchases pursuant to trading plans under rule 10b5-1 of the exchange act , which allow us to repurchase shares during periods when we otherwise might be prevented from doing so under insider trading laws or because of self-imposed trading blackout periods .
subsequent to december 31 , 2007 , we repurchased 4.3 million shares of our class a common stock for an aggregate of $ 163.7 million pursuant to this program .
in february 2008 , our board of directors approved a new stock repurchase program , pursuant to which we are authorized to purchase up to an additional $ 1.5 billion of our class a common stock .
purchases under this stock repurchase program are subject to us having available cash to fund repurchases , as further described in item 1a of this annual report under the caption 201crisk factors 2014we anticipate that we may need additional financing to fund our stock repurchase programs , to refinance our existing indebtedness and to fund future growth and expansion initiatives 201d and item 7 of this annual report under the caption 201cmanagement 2019s discussion and analysis of financial condition and results of operations 2014liquidity and capital resources . 201d .
"""

def extract_q1_2008_repurchase(sentence_block: str):
    """Extract the number of shares (in millions) and the aggregate cost (in millions)
    for the repurchases that occurred *subsequent to December 31, 2007* which
    is the data given for Q1 2008 in the narrative. Returns (shares, cost).
    """
    # Regex to capture patterns like "repurchased 4.3 million shares ... $ 163.7 million"
    pattern = re.compile(r"repurchased\s+([\d,.]+)\s+million\s+shares[^$]*?\$\s*([\d,.]+)\s+million",
                         flags=re.IGNORECASE | re.DOTALL)

    match = pattern.search(sentence_block)
    if not match:
        raise ValueError("Could not find repurchase information for Q1 2008 in the scenario text.")

    shares_million_str, cost_million_str = match.groups()

    # Remove commas that may appear as thousand separators
    shares_million = float(shares_million_str.replace(',', ''))
    cost_million = float(cost_million_str.replace(',', ''))

    return shares_million, cost_million


def compute_average_price_per_share(shares_million: float, cost_million: float) -> float:
    """Compute the average price per share given totals expressed in millions."""
    shares = shares_million * 1_000_000
    cost = cost_million * 1_000_000
    if shares == 0:
        raise ZeroDivisionError("Share count is zero, cannot divide by zero.")
    return cost / shares


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    shares_million, cost_million = extract_q1_2008_repurchase(SCENARIO)
    avg_price = compute_average_price_per_share(shares_million, cost_million)

    # Round to two decimal places as shown in the expected answer
    answer = f"{avg_price:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()