import re, argparse, json, sys, os

def extract_closing_price(text):
    # Look for pattern like "$ 10.26" near "last reported closing price"
    pattern = r"last reported closing price[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)"
    m = re.search(pattern, text, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Closing price not found")
    return float(m.group(1))

def extract_holders(text):
    # Look for pattern like "approximately 188 holders of record"
    pattern = r"approximately\s+([0-9]+)\s+holders of record"
    m = re.search(pattern, text, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Number of holders not found")
    return int(m.group(1))

def calculate_market_cap(price, holders):
    # According to the scenario explanation, market cap is derived as price * holders
    return round(price * holders, 2)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # Scenario text (usually this would be read from an external source, but
    # for the purpose of the deterministic initial solution it is embedded here)
    scenario_text = (
        "table of contents part ii price range our common stock commenced trading on the nasdaq national market under the symbol 201cmktx 201d on november 5 , 2004 . "
        "prior to that date , there was no public market for our common stock . "
        "on november 4 , 2004 , the registration statement relating to our initial public offering was declared effective by the sec . "
        "the high and low bid information for our common stock , as reported by nasdaq , was as follows : on march 28 , 2005 , the last reported closing price of our common stock on the nasdaq national market was $ 10.26 . "
        "holders there were approximately 188 holders of record of our common stock as of march 28 , 2005 . "
        "dividend policy we have not declared or paid any cash dividends on our capital stock since our inception . "
        "we intend to retain future earnings to finance the operation and expansion of our business and do not anticipate paying any cash dividends in the foreseeable future . "
        "in the event we decide to declare dividends on our common stock in the future , such declaration will be subject to the discretion of our board of directors . "
        "our board may take into account such matters as general business conditions , our financial results , capital requirements , contractual , legal , and regulatory restrictions on the payment of dividends by us to our stockholders or by our subsidiaries to us and any such other factors as our board may deem relevant . "
        "use of proceeds on november 4 , 2004 , the registration statement relating to our initial public offering ( no . 333-112718 ) was declared effective . "
        "we received net proceeds from the sale of the shares of our common stock in the offering of $ 53.9 million , at an initial public offering price of $ 11.00 per share , after deducting underwriting discounts and commissions and estimated offering expenses . "
        "additionally , prior to the closing of the initial public offering , all outstanding shares of convertible preferred stock were converted into 14484493 shares of common stock and 4266310 shares of non-voting common stock . "
        "the underwriters for our initial public offering were credit suisse first boston llc , j.p . morgan securities inc. , banc of america securities llc , bear , stearns & co . inc . and ubs securities llc . "
        "all of the underwriters are affiliates of some of our broker-dealer clients and affiliates of some our institutional investor clients . "
        "in addition , affiliates of all the underwriters are stockholders of ours . "
        "except for salaries , and reimbursements for travel expenses and other out-of-pocket costs incurred in the ordinary course of business , none of the proceeds from the offering have been paid by us , directly or indirectly , to any of our directors or officers or any of their associates , or to any persons owning ten percent or more of our outstanding stock or to any of our affiliates . "
        "as of december 31 , 2004 , we have not used any of the net proceeds from the initial public offering for product development costs , sales and marketing activities and working capital . "
        "we have invested the proceeds from the offering in cash and cash equivalents and short-term marketable securities pending their use for these or other purposes . "
        "item 5 . market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities november 5 , 2004 december 31 , 2004 ."
    )

    closing_price = extract_closing_price(scenario_text)
    holders = extract_holders(scenario_text)
    market_cap = calculate_market_cap(closing_price, holders)

    answer = f"$ {market_cap:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
