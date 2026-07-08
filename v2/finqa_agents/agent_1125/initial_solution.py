import argparse
import re
import textwrap


def extract_shares_and_price(scenario_text: str):
    """Parse the scenario description to obtain the number of shares that
    vested during 2009 and the weighted-average market value per share.
    Returns (shares:int, price:float).
    """
    # 1. Locate the table row that corresponds to the vested awards.
    vested_row = None
    for line in scenario_text.splitlines():
        # the table rows begin with a pipe symbol
        if line.lower().startswith("|vested awards"):
            vested_row = line
            break

    if vested_row is None:
        raise ValueError("Could not find the vested awards row in the scenario text.")

    # Example of vested_row:
    # |vested awards ( 1 )|-148011884 ( 148011884 )|$ 25.96|
    # We want the absolute number of shares, i.e. the positive number in parentheses.
    shares_field = vested_row.split("|")[2]  # second column after the row title

    # Grab every numeric token from that field.  There are usually two numbers:
    #   the negative one and the positive one in parentheses.  We take the last
    #   because it is the positive absolute value.
    numbers = re.findall(r"\d[\d,]*", shares_field)
    if not numbers:
        raise ValueError("No numeric value for shares found in vested row.")

    shares_str = numbers[-1].replace(",", "")
    shares = int(shares_str)

    # 2. Extract the weighted-average market value per share from the footnote.
    #    The footnote phrase is: "approximately $ 3.64 per share" (spacing may vary).
    price_match = re.search(r"approximately\s*\$\s*([0-9]+(?:\.[0-9]+)?)", scenario_text, re.IGNORECASE)
    if price_match is None:
        raise ValueError("Could not find the weighted-average market value per share in the scenario text.")
    price = float(price_match.group(1))

    return shares, price


def main():
    parser = argparse.ArgumentParser(description="Compute the approximate fair value of shares vested in 2009.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Full scenario description with the relevant table and footnote.
    scenario = textwrap.dedent("""
        shares of citigroup common stock .
        the number of shares to be delivered will equal the cse award value divided by the then fair market value of the common stock .
        for cses awarded to certain employees whose compensation structure was approved by the special master , 50% ( 50 % ) of the shares to be delivered in april 2010 will be subject to restrictions on sale and transfer until january 20 , 2011 .
        in lieu of 2010 cap awards , certain retirement-eligible employees were instead awarded cses payable in april 2010 , but any shares that are to be delivered in april 2010 ( subject to stockholder approval ) will be subject to restrictions on sale or transfer that will lapse in four equal annual installments beginning january 20 , 2011 .
        cse awards have generally been accrued as compensation expenses in the year 2009 and will be recorded as a liability from the january 2010 grant date until the settlement date in april 2010 .
        if stockholders approve delivery of citigroup stock for the cse awards , cse awards will likely be paid as new issues of common stock as an exception to the company 2019s practice of delivering shares from treasury stock , and the recorded liability will be reclassified as equity at that time .
        in january 2009 , members of the management executive committee ( except the ceo and cfo ) received 30% ( 30 % ) of their incentive awards for 2008 as performance vesting-equity awards .
        these awards vest 50% ( 50 % ) if the price of citigroup common stock meets a price target of $ 10.61 , and 50% ( 50 % ) for a price target of $ 17.85 , in each case on or prior to january 14 , 2013 .
        the price target will be met only if the nyse closing price equals or exceeds the applicable price target for at least 20 nyse trading days within any period of 30 consecutive nyse trading days ending on or before january 14 , 2013 .
        any shares that have not vested by such date will vest according to a fraction , the numerator of which is the share price on the delivery date and the denominator of which is the price target of the unvested shares .
        no dividend equivalents are paid on unvested awards .
        fair value of the awards is recognized as compensation expense ratably over the vesting period .
        on july 17 , 2007 , the committee approved the management committee long-term incentive plan ( mc ltip ) ( pursuant to the terms of the shareholder-approved 1999 stock incentive plan ) under which participants received an equity award that could be earned based on citigroup 2019s performance against various metrics relative to peer companies and publicly- stated return on equity ( roe ) targets measured at the end of each calendar year beginning with 2007 .
        the final expense for each of the three consecutive calendar years was adjusted based on the results of the roe tests .
        no awards were earned for 2009 , 2008 or 2007 and no shares were issued because performance targets were not met .
        no new awards were made under the mc ltip since the initial award in july 2007 .
        cap participants in 2008 , 2007 , 2006 and 2005 , and fa cap participants in those years and in 2009 , could elect to receive all or part of their award in stock options .
        the figures presented in the stock option program tables ( see 201cstock option programs 201d below ) include options granted in lieu of cap and fa cap stock awards in those years .
        a summary of the status of citigroup 2019s unvested stock awards at december 31 , 2009 and changes during the 12 months ended december 31 , 2009 are presented below : unvested stock awards shares weighted-average grant date fair value .

        |unvested stock awards|shares|weighted-average grant date fair value|
        |-|-|-|
        |unvested at january 1 2009|226210859|$ 36.23|
        |new awards|162193923|$ 4.35|
        |cancelled awards|-51873773 ( 51873773 )|$ 26.59|
        |deleted awards|-568377 ( 568377 )|$ 13.91|
        |vested awards ( 1 )|-148011884 ( 148011884 )|$ 25.96|
        |unvested at december 31 2009|187950748|$ 19.53|

        ( 1 ) the weighted-average market value of the vestings during 2009 was approximately $ 3.64 per share .
        at december 31 , 2009 , there was $ 1.6 billion of total unrecognized compensation cost related to unvested stock awards net of the forfeiture provision .
        that cost is expected to be recognized over a weighted-average period of 1.3 years. .
    """)

    shares, price = extract_shares_and_price(scenario)
    fair_value = shares * price

    answer = f"{fair_value:.2f}"

    # Write the answer to the output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
