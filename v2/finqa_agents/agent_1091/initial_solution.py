import argparse, re, json, sys, textwrap

def extract_cash_balances(scenario_text: str):
    """Return tuple (value_2013, value_2012) as floats for cash equivalents row"""
    # isolate the markdown style table in the scenario text
    table_pattern = re.compile(r"\|.*?\|", re.DOTALL)
    matches = table_pattern.findall(scenario_text)
    if not matches:
        # fallback: split by lines and find row directly
        lines = scenario_text.splitlines()
    else:
        # matches returns overlapping substrings; easier approach:
        lines = [l for l in scenario_text.splitlines() if l.startswith('|')]
    cash_row = None
    for line in lines:
        if 'cash cash equivalents and marketable securities' in line.lower():
            cash_row = line
            break
    if cash_row is None:
        raise ValueError('Cash row not found in scenario.')
    # Row like: |cash cash equivalents and marketable securities|$ 1642.1|$ 2590.8|
    parts = [p.strip() for p in cash_row.strip().strip('|').split('|')]
    if len(parts) < 3:
        raise ValueError('Unexpected table row format.')
    def to_float(value_str: str):
        value_str = value_str.replace('$', '').replace(',', '').strip()
        try:
            return float(value_str)
        except ValueError:
            # maybe parentheses or other characters
            value_str = re.sub(r'[^0-9.+-]', '', value_str)
            return float(value_str)
    value_2013 = to_float(parts[1])
    value_2012 = to_float(parts[2])
    return value_2013, value_2012

def compute_growth_rate(curr: float, prev: float) -> float:
    return (curr - prev) / prev * 100.0

def format_percentage(value: float) -> str:
    # Round to one decimal place, keep sign
    formatted = f"{value:.1f}%"
    # Ensure we have minus sign for negative numbers
    return formatted

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario_text = textwrap.dedent("""
    management 2019s discussion and analysis of financial condition and results of operations 2013 ( continued ) ( amounts in millions , except per share amounts ) net cash used in investing activities during 2012 primarily related to payments for capital expenditures and acquisitions , partially offset by the net proceeds of $ 94.8 received from the sale of our remaining holdings in facebook .
    capital expenditures of $ 169.2 primarily related to computer hardware and software , and leasehold improvements .
    capital expenditures increased in 2012 compared to the prior year , primarily due to an increase in leasehold improvements made during the year .
    payments for acquisitions of $ 145.5 primarily related to payments for new acquisitions .
    financing activities net cash used in financing activities during 2013 primarily related to the purchase of long-term debt , the repurchase of our common stock , and payment of dividends .
    we redeemed all $ 600.0 in aggregate principal amount of our 10.00% ( 10.00 % ) notes .
    in addition , we repurchased 31.8 shares of our common stock for an aggregate cost of $ 481.8 , including fees , and made dividend payments of $ 126.0 on our common stock .
    net cash provided by financing activities during 2012 primarily reflected net proceeds from our debt transactions .
    we issued $ 300.0 in aggregate principal amount of 2.25% ( 2.25 % ) senior notes due 2017 ( the 201c2.25% ( 201c2.25 % ) notes 201d ) , $ 500.0 in aggregate principal amount of 3.75% ( 3.75 % ) senior notes due 2023 ( the 201c3.75% ( 201c3.75 % ) notes 201d ) and $ 250.0 in aggregate principal amount of 4.00% ( 4.00 % ) senior notes due 2022 ( the 201c4.00% ( 201c4.00 % ) notes 201d ) .
    the proceeds from the issuance of the 4.00% ( 4.00 % ) notes were applied towards the repurchase and redemption of $ 399.6 in aggregate principal amount of our 4.25% ( 4.25 % ) notes .
    offsetting the net proceeds from our debt transactions was the repurchase of 32.7 shares of our common stock for an aggregate cost of $ 350.5 , including fees , and dividend payments of $ 103.4 on our common stock .
    foreign exchange rate changes the effect of foreign exchange rate changes on cash and cash equivalents included in the consolidated statements of cash flows resulted in a decrease of $ 94.1 in 2013 .
    the decrease was primarily a result of the u.s .
    dollar being stronger than several foreign currencies , including the australian dollar , brazilian real , japanese yen , canadian dollar and south african rand as of december 31 , 2013 compared to december 31 , 2012 .
    the effect of foreign exchange rate changes on cash and cash equivalents included in the consolidated statements of cash flows resulted in a decrease of $ 6.2 in 2012 .
    the decrease was a result of the u.s .
    dollar being stronger than several foreign currencies , including the brazilian real and south african rand , offset by the u.s .
    dollar being weaker than other foreign currencies , including the australian dollar , british pound and the euro , as of as of december 31 , 2012 compared to december 31 , 2011. .

    ----
    Table:

    |balance sheet data|december 31 , 2013|december 31 , 2012|
    |-|-|-|
    |cash cash equivalents and marketable securities|$ 1642.1|$ 2590.8|
    |short-term borrowings|$ 179.1|$ 172.1|
    |current portion of long-term debt|353.6|216.6|
    |long-term debt|1129.8|2060.8|
    |total debt|$ 1662.5|$ 2449.5|
    ----

    liquidity outlook we expect our cash flow from operations , cash and cash equivalents to be sufficient to meet our anticipated operating requirements at a minimum for the next twelve months .
    we also have a committed corporate credit facility as well as uncommitted facilities available to support our operating needs .
    we continue to maintain a disciplined approach to managing liquidity , with flexibility over significant uses of cash , including our capital expenditures , cash used for new acquisitions , our common stock repurchase program and our common stock dividends. .
    """)

    value_2013, value_2012 = extract_cash_balances(scenario_text)
    growth_rate = compute_growth_rate(value_2013, value_2012)
    answer = format_percentage(growth_rate)

    # write answer
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
