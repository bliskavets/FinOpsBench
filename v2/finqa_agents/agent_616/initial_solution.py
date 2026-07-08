import argparse, re, textwrap, sys, json

def extract_table_from_text(text):
    """Extract markdown like table rows as list of (col1, col2)."""
    lines = text.splitlines()
    table_started = False
    rows = []
    for line in lines:
        if line.strip().startswith('|') and 'year' in line and 'amount' in line:
            table_started = True
            continue  # skip header
        if table_started:
            # stop if separator of dashes or blank line encountered
            if not line.strip() or not line.strip().startswith('|'):
                break
            # skip the separator row with |-|-
            if re.match(r"\|\s*-+\s*\|", line):
                continue
            parts = [p.strip() for p in line.strip().strip('|').split('|')]
            if len(parts) >= 2:
                rows.append((parts[0], parts[1]))
    return rows


def parse_amount(amount_str):
    # remove $ , commas, parentheses, spaces, 'total' word etc.
    clean = amount_str.lower().replace('$', '').replace(',', '').strip()
    # sometimes there is a leading currency or trailing description
    try:
        return float(re.findall(r"[-+]?[0-9]*\.?[0-9]+", clean)[0])
    except IndexError:
        raise ValueError(f"Cannot parse numeric amount from '{amount_str}'")


def compute_percentage(rows, year='2017'):
    amt_year = None
    total = None
    for y, amt in rows:
        if y == year:
            amt_year = parse_amount(amt)
        if y.lower().startswith('total'):
            total = parse_amount(amt)
    if amt_year is None or total is None:
        raise ValueError("Required data not found in table")
    return round(amt_year / total * 100, 1)


def main(output_path):
    scenario_text = textwrap.dedent("""
    future payments that will not be paid because of an early redemption , which is discounted at a fixed spread over a comparable treasury security .
    the unamortized discount and debt issuance costs are being amortized over the remaining term of the 2022 notes .
    2021 notes .
    in may 2011 , the company issued $ 1.5 billion in aggregate principal amount of unsecured unsubordinated obligations .
    these notes were issued as two separate series of senior debt securities , including $ 750 million of 4.25% ( 4.25 % ) notes maturing in may 2021 and $ 750 million of floating rate notes , which were repaid in may 2013 at maturity .
    net proceeds of this offering were used to fund the repurchase of blackrock 2019s series b preferred from affiliates of merrill lynch & co. , inc .
    interest on the 4.25% ( 4.25 % ) notes due in 2021 ( 201c2021 notes 201d ) is payable semi-annually on may 24 and november 24 of each year , which commenced november 24 , 2011 , and is approximately $ 32 million per year .
    the 2021 notes may be redeemed prior to maturity at any time in whole or in part at the option of the company at a 201cmake-whole 201d redemption price .
    the unamortized discount and debt issuance costs are being amortized over the remaining term of the 2021 notes .
    2019 notes .
    in december 2009 , the company issued $ 2.5 billion in aggregate principal amount of unsecured and unsubordinated obligations .
    these notes were issued as three separate series of senior debt securities including $ 0.5 billion of 2.25% ( 2.25 % ) notes , which were repaid in december 2012 , $ 1.0 billion of 3.50% ( 3.50 % ) notes , which were repaid in december 2014 at maturity , and $ 1.0 billion of 5.0% ( 5.0 % ) notes maturing in december 2019 ( the 201c2019 notes 201d ) .
    net proceeds of this offering were used to repay borrowings under the cp program , which was used to finance a portion of the acquisition of barclays global investors from barclays on december 1 , 2009 , and for general corporate purposes .
    interest on the 2019 notes of approximately $ 50 million per year is payable semi-annually in arrears on june 10 and december 10 of each year .
    these notes may be redeemed prior to maturity at any time in whole or in part at the option of the company at a 201cmake-whole 201d redemption price .
    the unamortized discount and debt issuance costs are being amortized over the remaining term of the 2019 notes .
    2017 notes .
    in september 2007 , the company issued $ 700 million in aggregate principal amount of 6.25% ( 6.25 % ) senior unsecured and unsubordinated notes maturing on september 15 , 2017 ( the 201c2017 notes 201d ) .
    a portion of the net proceeds of the 2017 notes was used to fund the initial cash payment for the acquisition of the fund-of-funds business of quellos and the remainder was used for general corporate purposes .
    interest is payable semi-annually in arrears on march 15 and september 15 of each year , or approximately $ 44 million per year .
    the 2017 notes may be redeemed prior to maturity at any time in whole or in part at the option of the company at a 201cmake-whole 201d redemption price .
    the unamortized discount and debt issuance costs are being amortized over the remaining term of the 2017 notes .
    13 .
    commitments and contingencies operating lease commitments the company leases its primary office spaces under agreements that expire through 2035 .
    future minimum commitments under these operating leases are as follows : ( in millions ) .

    |year|amount|
    |-|-|
    |2017|142|
    |2018|135|
    |2019|125|
    |2020|120|
    |2021|112|
    |thereafter|404|
    |total|$ 1038|
    """)

    rows = extract_table_from_text(scenario_text)
    percentage = compute_percentage(rows, '2017')
    answer = f"{percentage}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute future minimum commitments percentage for 2017.")
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()
    main(args.output)
