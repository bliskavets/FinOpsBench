import argparse, re, math, json, sys, os
from decimal import Decimal, ROUND_HALF_UP

def extract_first_number(pattern: str, text: str):
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # remove commas from captured number
    num_str = match.group(1).replace(',', '')
    return Decimal(num_str)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()

    # Scenario description and table (as provided in the task statement)
    scenario = """
cdw corporation and subsidiaries notes to consolidated financial statements holders of class b common units in connection with the distribution is subject to any vesting provisions previously applicable to the holder 2019s class b common units .
class b common unit holders received 3798508 shares of restricted stock with respect to class b common units that had not yet vested at the time of the distribution .
for the year ended december 31 , 2013 , 1200544 shares of such restricted stock vested/settled and 5931 shares were forfeited .
as of december 31 , 2013 , 2592033 shares of restricted stock were outstanding .
stock options in addition , in connection with the ipo , the company issued 1268986 stock options to the class b common unit holders to preserve their fully diluted equity ownership percentage .
these options were issued with a per-share exercise price equal to the ipo price of $ 17.00 and are also subject to the same vesting provisions as the class b common units to which they relate .
the company also granted 19412 stock options under the 2013 ltip during the year ended december 31 , 2013 .
restricted stock units ( 201crsus 201d ) in connection with the ipo , the company granted 1416543 rsus under the 2013 ltip at a weighted- average grant-date fair value of $ 17.03 per unit .
the rsus cliff-vest at the end of four years .
valuation information the company attributes the value of equity-based compensation awards to the various periods during which the recipient must perform services in order to vest in the award using the straight-line method .
post-ipo equity awards the company has elected to use the black-scholes option pricing model to estimate the fair value of stock options granted .
the black-scholes option pricing model incorporates various assumptions including volatility , expected term , risk-free interest rates and dividend yields .
----
Table:

|assumptions|year ended december 31 2013|
|-|-|
|weighted-average grant date fair value|$ 4.75|
|weighted-average volatility ( 1 )|35.00% ( 35.00 % )|
|weighted-average risk-free rate ( 2 )|1.58% ( 1.58 % )|
|dividend yield|1.00% ( 1.00 % )|
|expected term ( in years ) ( 3 )|5.4|
----
    """

    # Extract number of RSUs granted
    rsus_pattern = r"granted\s+([0-9,]+)\s+rsus"
    rsus_count = extract_first_number(rsus_pattern, scenario)

    # Extract weighted-average grant-date fair value for RSUs (the $17.03 number in the narrative)
    price_pattern = r"weighted-\s*average grant-date fair value of \$\s*([0-9]+\.[0-9]+)"
    price_per_unit = extract_first_number(price_pattern, scenario)

    # Calculate total deemed proceeds
    total_proceeds = (rsus_count * price_per_unit).quantize(Decimal('1'), rounding=ROUND_HALF_UP)

    # Write answer as an integer string with no formatting commas
    with open(args.output, 'w') as f_out:
        f_out.write(str(total_proceeds))

if __name__ == '__main__':
    main()