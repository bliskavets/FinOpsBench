import argparse
import re
import json

# Raw scenario text including the table – in a real setting this would be supplied
SCENARIO_TEXT = r"""
hologic , inc .
notes to consolidated financial statements ( continued ) ( in thousands , except per share data ) fiscal 2007 acquisition : acquisition of biolucent , inc .
on september 18 , 2007 the company completed the acquisition of biolucent , inc .
( 201cbiolucent 201d ) pursuant to a definitive agreement dated june 20 , 2007 .
...
 the aggregate purchase price for biolucent was approximately $ 73200 , consisting of approximately $ 6800 in cash and 2314 shares of hologic common stock valued at approximately $ 63200 , debt assumed and paid off of approximately $ 1600 and approximately $ 1600 for acquisition related fees and expenses .
 ...
----
Table:

|net tangible assets acquired as of september 18 2007|$ 2800|
|-|-|
|developed technology and know how|12300|
|customer relationship|17000|
|trade name|2800|
|deferred income tax liabilities net|-9500 ( 9500 )|
|goodwill|47800|
|final purchase price|$ 73200|
----
"""


def extract_share_valuation(text: str):
    """Extract number of shares and their total valuation from the scenario text.
    Returns (shares:int, valuation:float) if found else raises ValueError."""
    # Regular expression to capture something like:
    # "2314 shares of hologic common stock valued at approximately $ 63200"
    pattern = re.compile(r"([\d,]+)\s+shares[^$]+\$\s*([\d,]+)")
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate shares and valuation information in the text.")
    shares_str, valuation_str = match.groups()
    shares = int(shares_str.replace(',', ''))
    valuation = float(valuation_str.replace(',', ''))
    return shares, valuation


def calculate_price_per_share(shares: int, valuation: float) -> float:
    """Calculate the price per share rounded to one decimal place."""
    price = valuation / shares
    # Round to one decimal as appears in expected answer
    return round(price, 1)


def main(output_path: str):
    shares, valuation = extract_share_valuation(SCENARIO_TEXT.lower())  # make text lowercase for robustness
    price_per_share = calculate_price_per_share(shares, valuation)
    # Write the answer as a string
    with open(output_path, 'w') as f:
        f.write(str(price_per_share))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the estimated price of Hologic common stock used in the Biolucent acquisition.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
