import argparse
import re

SCENARIO_TEXT = """
hologic , inc .
notes to consolidated financial statements ( continued ) ( in thousands , except per share data ) its supply chain and improve manufacturing margins .
the combination of the companies should also facilitate further manufacturing efficiencies and accelerate research and development of new detector products .
aeg was a privately held group of companies headquartered in warstein , germany , with manufacturing operations in germany , china and the united states .
the aggregate purchase price for aeg was approximately $ 31300 ( subject to adjustment ) consisting of eur $ 24100 in cash and 110 shares of hologic common stock valued at $ 5300 , and approximately $ 1900 for acquisition related fees and expenses .
the company determined the fair value of the shares issued in connection with the acquisition in accordance with eitf issue no .
99-12 , determination of the measurement date for the market price of acquirer securities issued in a purchase business combination .
these 110 shares were subject to contingent put options pursuant to which the holders had the option to resell the shares to the company during a period of one year following the completion of the acquisition if the closing price of the company 2019s stock falls and remains below a threshold price .
the put options were never exercised and expired on may 2 , 2007 .
"""

def extract_fair_value(text: str) -> float:
    """Extract number of shares and total valuation, then compute per share fair value."""
    # Find pattern like "110 shares of hologic common stock valued at $ 5300"
    pattern = re.compile(r"(\d+(?:,\d+)*)\s+shares[^$]*\$\s*(\d+(?:,\d+)*(?:\.\d+)?)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate share information in the scenario text.")
    shares_str, total_value_str = match.groups()
    shares = int(shares_str.replace(',', ''))
    total_value = float(total_value_str.replace(',', ''))
    if shares == 0:
        raise ValueError("Share count is zero, cannot compute per share value.")
    per_share = total_value / shares
    return round(per_share, 1)

def main():
    parser = argparse.ArgumentParser(description="Calculate the fair value of Hologic common stock per share.")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()

    fair_value = extract_fair_value(SCENARIO_TEXT)

    with open(args.output, 'w') as f:
        # The expected format is a plain string with the numeric answer
        f.write(str(fair_value))

if __name__ == "__main__":
    main()
