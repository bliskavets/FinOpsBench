import argparse, re, json, math, textwrap, sys

def extract_rent_expenses(text: str):
    """Return a dict mapping year -> rent expense (float, in millions)."""
    # Look for the sentence that contains the three values and the years 2016, 2015, 2014
    # Example fragment:
    # "included in selling , general and administrative expense was rent expense of $ 109.0 million , $ 83.0 million and $ 59.0 million for the years ended december 31 , 2016 , 2015 and 2014 , respectively ."
    pattern = re.compile(
        r"rent expense of \$\s*([\d\.]+)\s*million\s*,\s*\$\s*([\d\.]+)\s*million\s*"  # 2016, 2015
        r"(?:and\s*\$\s*([\d\.]+)\s*million\s*)?"  # 2014 (optional capture)
        r"[^\n]*?2016\s*,\s*2015(?:\s*and\s*2014)?",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find rent expense values for 2016 and 2015 in the provided text.")

    rent_2016 = float(match.group(1))
    rent_2015 = float(match.group(2))
    # 2014 if needed: match.group(3)
    return {2016: rent_2016, 2015: rent_2015}


def calculate_percentage_change(old: float, new: float) -> int:
    """Return the percentage change rounded to the nearest whole number."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    change = (new - old) / old * 100
    # Round to nearest whole number as per typical financial reporting (31%)
    return int(round(change))


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in rent expenses from 2015 to 2016.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Scenario description embedded here (would normally be read from a file or another source)
    scenario_description = textwrap.dedent(
        """
        interest expense , net was $ 26.4 million , $ 14.6 million , and $ 5.3 million for the years ended december 31 , 2016 , 2015 and 2014 , respectively .
        interest expense includes the amortization of deferred financing costs , bank fees , capital and built-to-suit lease interest and interest expense under the credit and other long term debt facilities .
        amortization of deferred financing costs was $ 1.2 million , $ 0.8 million , and $ 0.6 million for the years ended december 31 , 2016 , 2015 and 2014 , respectively .
        the company monitors the financial health and stability of its lenders under the credit and other long term debt facilities , however during any period of significant instability in the credit markets lenders could be negatively impacted in their ability to perform under these facilities .
        6 .
        commitments and contingencies obligations under operating leases the company leases warehouse space , office facilities , space for its brand and factory house stores and certain equipment under non-cancelable operating leases .
        the leases expire at various dates through 2033 , excluding extensions at the company 2019s option , and include provisions for rental adjustments .
        the table below includes executed lease agreements for brand and factory house stores that the company did not yet occupy as of december 31 , 2016 and does not include contingent rent the company may incur at its stores based on future sales above a specified minimum or payments made for maintenance , insurance and real estate taxes .
        included in selling , general and administrative expense was rent expense of $ 109.0 million , $ 83.0 million and $ 59.0 million for the years ended december 31 , 2016 , 2015 and 2014 , respectively .
        included in these amounts was contingent rent expense of $ 13.0 million , $ 11.0 million and $ 11.0 million for the years ended december 31 , 2016 , 2015 and 2014 , respectively .
        sports marketing and other commitments within the normal course of business , the company enters into contractual commitments in order to promote the company 2019s brand and products .
        these commitments include sponsorship agreements with teams and athletes on the collegiate and professional levels , official supplier agreements , athletic event sponsorships and other marketing commitments .
        the following is a schedule of the company 2019s future minimum payments under its sponsorship and other marketing agreements as of december 31 .
        """
    )

    rents = extract_rent_expenses(scenario_description)
    pct_change = calculate_percentage_change(rents[2015], rents[2016])
    answer = f"{pct_change}%"

    # Write answer to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()