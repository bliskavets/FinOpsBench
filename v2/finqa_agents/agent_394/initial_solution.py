import re
import argparse

scenario_description = """
american tower corporation and subsidiaries notes to consolidated financial statements as of december 31 , 2010 , total unrecognized compensation expense related to unvested restricted stock units granted under the 2007 plan was $ 57.5 million and is expected to be recognized over a weighted average period of approximately two years .
employee stock purchase plan 2014the company maintains an employee stock purchase plan ( 201cespp 201d ) for all eligible employees .
under the espp , shares of the company 2019s common stock may be purchased during bi-annual offering periods at 85% ( 85 % ) of the lower of the fair market value on the first or the last day of each offering period .
employees may purchase shares having a value not exceeding 15% ( 15 % ) of their gross compensation during an offering period and may not purchase more than $ 25000 worth of stock in a calendar year ( based on market values at the beginning of each offering period ) .
the offering periods run from june 1 through november 30 and from december 1 through may 31 of each year .
during the 2010 , 2009 and 2008 offering periods employees purchased 75354 , 77509 and 55764 shares , respectively , at weighted average prices per share of $ 34.16 , $ 23.91 and $ 30.08 , respectively .
the fair value of the espp offerings is estimated on the offering period commencement date using a black-scholes pricing model with the expense recognized over the expected life , which is the six month offering period over which employees accumulate payroll deductions to purchase the company 2019s common stock .
the weighted average fair value for the espp shares purchased during 2010 , 2009 and 2008 was $ 9.43 , $ 6.65 and $ 7.89 , respectively .
at december 31 , 2010 , 8.7 million shares remain reserved for future issuance under the plan .
key assumptions used to apply this pricing model for the years ended december 31 , are as follows: .
"""

def extract_2009_cash_received(text: str) -> float:
    """Extract the number of shares purchased and price per share for 2009 and
    compute total cash received in millions of dollars."""
    # Extract the trio of share quantities (2010, 2009, 2008) in order
    shares_match = re.search(r"employees purchased\s+([\d,]+)\s*,\s*([\d,]+)\s*and\s*([\d,]+)\s*shares", text)
    if not shares_match:
        raise ValueError("Could not locate share quantities in the text.")
    shares_2010, shares_2009, shares_2008 = [int(s.replace(',', '')) for s in shares_match.groups()]

    # Extract the trio of weighted average prices in the same sentence/order
    price_match = re.search(r"prices per share of \$\s*([\d]+\.[\d]+)\s*,\s*\$\s*([\d]+\.[\d]+)\s*and\s*\$\s*([\d]+\.[\d]+)", text)
    if not price_match:
        raise ValueError("Could not locate price values in the text.")
    price_2010, price_2009, price_2008 = [float(p) for p in price_match.groups()]

    # Compute total cash received for 2009
    total_cash_2009 = shares_2009 * price_2009  # in dollars
    total_cash_2009_millions = total_cash_2009 / 1_000_000  # convert to millions
    return total_cash_2009_millions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer should be stored")
    args = parser.parse_args()

    cash_received_mil = extract_2009_cash_received(scenario_description)
    # Round to one decimal as in the provided correct answer "1.9"
    answer = f"{cash_received_mil:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
