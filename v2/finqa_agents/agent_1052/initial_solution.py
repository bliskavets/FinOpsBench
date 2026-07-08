import argparse, re, textwrap, sys, json

def extract_total_2014_coverage(text: str) -> int:
    """Extract the total catastrophe reinsurance coverage obtained in 2014 (in thousands)."""
    # We will focus on the block that explicitly says "two collateralized reinsurance agreements" and mentions 2014.
    # This block contains two agreements with 250000 and 200000 thousand coverage respectively.
    pattern_block = re.compile(r"([^.]{0,1200}?two\s+collateralized\s+reinsurance\s+agreements[^.]*2014[^.]*\.)", re.IGNORECASE | re.DOTALL)
    match = pattern_block.search(text)
    if not match:
        # Fallback – search line-by-line but keep a 300-character context window around the phrase
        window_pat = re.compile(r"two\s+collateralized\s+reinsurance\s+agreements", re.IGNORECASE)
        m2 = window_pat.search(text)
        if not m2:
            raise ValueError("Could not locate the relevant 2014 agreements block in the text.")
        start = max(0, m2.start() - 400)
        end   = min(len(text), m2.end() + 800)
        candidate = text[start:end]
    else:
        candidate = match.group(0)

    # Now pick all numbers in the candidate that look like "$ 123456 thousand" preceding "reinsurance coverage"
    num_pat = re.compile(r"\$\s*([\d,]+)\s*thousand[^.]*reinsurance\s+coverage", re.IGNORECASE)
    numbers = [int(n.replace(",", "")) for n in num_pat.findall(candidate)]
    if not numbers:
        raise ValueError("No coverage numbers found inside the detected block.")
    return sum(numbers)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The scenario description (minus the table values) is embedded here as a raw multi-line string.
    scenario_text = textwrap.dedent("""
    junior subordinated debt securities payable in accordance with the provisions of the junior subordinated debt securities which were issued on march 29 , 2004 , holdings elected to redeem the $ 329897 thousand of 6.2% ( 6.2 % ) junior subordinated debt securities outstanding on may 24 , 2013 .
    as a result of the early redemption , the company incurred pre-tax expense of $ 7282 thousand related to the immediate amortization of the remaining capitalized issuance costs on the trust preferred securities .
    interest expense incurred in connection with these junior subordinated debt securities is as follows for the periods indicated: .
    
    reinsurance and trust agreements certain subsidiaries of group have established trust agreements , which effectively use the company 2019s investments as collateral , as security for assumed losses payable to certain non-affiliated ceding companies .
    at december 31 , 2015 , the total amount on deposit in trust accounts was $ 454384 thousand .
    on april 24 , 2014 , the company entered into two collateralized reinsurance agreements with kilimanjaro re limited ( 201ckilimanjaro 201d ) , a bermuda based special purpose reinsurer , to provide the company with catastrophe reinsurance coverage .
    these agreements are multi-year reinsurance contracts which cover specified named storm and earthquake events .
    the first agreement provides up to $ 250000 thousand of reinsurance coverage from named storms in specified states of the southeastern united states .
    the second agreement provides up to $ 200000 thousand of reinsurance coverage from named storms in specified states of the southeast , mid-atlantic and northeast regions of the united states and puerto rico as well as reinsurance coverage from earthquakes in specified states of the southeast , mid-atlantic , northeast and west regions of the united states , puerto rico and british columbia .
    on november 18 , 2014 , the company entered into a collateralized reinsurance agreement with kilimanjaro re to provide the company with catastrophe reinsurance coverage .
    this agreement is a multi-year reinsurance contract which covers specified earthquake events .
    the agreement provides up to $ 500000 thousand of reinsurance coverage from earthquakes in the united states , puerto rico and canada .
    on december 1 , 2015 the company entered into two collateralized reinsurance agreements with kilimanjaro re to provide the company with catastrophe reinsurance coverage .
    these agreements are multi-year reinsurance contracts which cover named storm and earthquake events .
    the first agreement provides up to $ 300000 thousand of reinsurance coverage from named storms and earthquakes in the united states , puerto rico and canada .
    the second agreement provides up to $ 325000 thousand of reinsurance coverage from named storms and earthquakes in the united states , puerto rico and canada .
    kilimanjaro has financed the various property catastrophe reinsurance coverage by issuing catastrophe bonds to unrelated , external investors .
    on april 24 , 2014 , kilimanjaro issued $ 450000 thousand of notes ( 201cseries 2014-1 notes 201d ) .
    on november 18 , 2014 , kilimanjaro issued $ 500000 thousand of notes ( 201cseries 2014-2 notes 201d ) .
    on december 1 , 2015 , kilimanjaro issued $ 625000 thousand of notes ( 201cseries 2015-1 notes ) .
    the proceeds from the issuance of the series 2014-1 notes , the series 2014-2 notes and the series 2015-1 notes are held in reinsurance trust throughout the duration of the applicable reinsurance agreements and invested solely in us government money market funds with a rating of at least 201caaam 201d by standard & poor 2019s. .
    """)

    total_coverage = extract_total_2014_coverage(scenario_text)

    # Write result to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_coverage))

if __name__ == "__main__":
    main()