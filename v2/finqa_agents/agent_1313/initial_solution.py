import argparse
import re

def extract_returns(line: str):
    """Extract numeric return values from a markdown table row."""
    # Split by pipe and strip whitespace
    parts = [p.strip() for p in line.split('|') if p.strip()]
    # first part is the company name – skip
    numeric_parts = parts[1:]
    # convert to float
    return [float(p.replace(',', '')) for p in numeric_parts]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario description with the embedded table
    scenario = """
    december 18 , 2007 , we issued an additional 23182197 shares of common stock to citadel .
    the issuances were exempt from registration pursuant to section 4 ( 2 ) of the securities act of 1933 , and each purchaser has represented to us that it is an 201caccredited investor 201d as defined in regulation d promulgated under the securities act of 1933 , and that the common stock was being acquired for investment .
    we did not engage in a general solicitation or advertising with regard to the issuances of the common stock and have not offered securities to the public in connection with the issuances .
    see item 1 .
    business 2014citadel investment .
    performance graph the following performance graph shows the cumulative total return to a holder of the company 2019s common stock , assuming dividend reinvestment , compared with the cumulative total return , assuming dividend reinvestment , of the standard & poor 2019s ( 201cs&p 201d ) 500 and the s&p super cap diversified financials during the period from december 31 , 2002 through december 31 , 2007. .

    ----
    Table:

    ||12/02|12/03|12/04|12/05|12/06|12/07|
    |-|-|-|-|-|-|-|
    |e*trade financial corporation|100.00|260.29|307.61|429.22|461.32|73.05|
    |s&p 500|100.00|128.68|142.69|149.70|173.34|182.87|
    |s&p super cap diversified financials|100.00|139.29|156.28|170.89|211.13|176.62|
    ----

    2022 $ 100 invested on 12/31/02 in stock or index-including reinvestment of dividends .
    fiscal year ending december 31 .
    2022 copyright a9 2008 , standard & poor 2019s , a division of the mcgraw-hill companies , inc .
    all rights reserved .
    www.researchdatagroup.com/s&p.htm .
    """

    # Find the lines of the markdown table
    table_lines = [line for line in scenario.split('\n') if line.strip().startswith('|')]

    # Find relevant rows
    e_trade_line = next(line for line in table_lines if 'e*trade financial corporation' in line.lower())
    sp_super_line = next(line for line in table_lines if 's&p super cap diversified financials' in line.lower())

    e_trade_returns = extract_returns(e_trade_line)
    sp_super_returns = extract_returns(sp_super_line)

    # The last element corresponds to 12/07
    e_trade_1207 = e_trade_returns[-1]
    sp_super_1207 = sp_super_returns[-1]

    difference = round(abs(e_trade_1207 - sp_super_1207), 2)

    answer = f"{difference}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()