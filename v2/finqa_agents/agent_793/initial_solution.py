import argparse
import re
import sys


def extract_redemption_cost(text: str) -> int:
    """Extract number of shares and price per share from the scenario text and return total cost."""
    # Regex to capture the clause describing the redemption
    # We look for something like: "redeemed all 5001 shares ... at a redemption price equal to $ 100000 per share"
    pattern = re.compile(
        r"redeemed\s+all\s+(?P<shares>[\d,]+)\s+shares[\s\S]+?at\s+a\s+redemption\s+price\s+equal\s+to\s+\$\s*(?P<price>[\d,]+)",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find redemption information in the provided text.")

    shares_str = match.group("shares").replace(",", "")
    price_str = match.group("price").replace(",", "")

    shares = int(shares_str)
    price_per_share = int(price_str)

    return shares * price_per_share


SCENARIO_TEXT = """
part ii item 5 2013 market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities ( a ) ( 1 ) our common stock is listed on the new york stock exchange and is traded under the symbol 201cpnc . 201d at the close of business on february 15 , 2013 , there were 75100 common shareholders of record .
holders of pnc common stock are entitled to receive dividends when declared by the board of directors out of funds legally available for this purpose .
our board of directors may not pay or set apart dividends on the common stock until dividends for all past dividend periods on any series of outstanding preferred stock have been paid or declared and set apart for payment .
# ... (text shortened in this excerpt for brevity)
( a ) in addition to the repurchases of pnc common stock during the fourth quarter of 2012 included in the table above , pnc redeemed all 5001 shares of its series m preferred stock on december 10 , 2012 as further described below .
as part of the national city transaction , we established the pnc non-cumulative perpetual preferred stock , series m ( the 201cseries m preferred stock 201d ) , which mirrored in all material respects the former national city non-cumulative perpetual preferred stock , series e .
on december 10 , 2012 , pnc issued $ 500.1 million aggregate liquidation amount ( 5001 shares ) of the series m preferred stock to the national city preferred capital trust i ( the 201ctrust 201d ) as required pursuant to the settlement of a stock purchase contract agreement between the trust and pnc dated as of january 30 , 2008 .
immediately upon such issuance , pnc redeemed all 5001 shares of the series m preferred stock from the trust on december 10 , 2012 at a redemption price equal to $ 100000 per share .
"""


def main():
    parser = argparse.ArgumentParser(description="Compute total cash cost of PNC redemption of Series M preferred stock.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    total_cost = extract_redemption_cost(SCENARIO_TEXT)

    # Write the answer (as integer without formatting) to the specified output
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_cost))


if __name__ == "__main__":
    main()