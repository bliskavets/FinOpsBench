import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

def extract_closing_price(text: str) -> Decimal:
    """Extract the closing price that follows the phrase 'last reported closing price'.
    Returns it as Decimal.
    """
    # Locate the phrase to narrow search window
    marker = "last reported closing price"
    idx = text.lower().find(marker)
    if idx == -1:
        raise ValueError("Could not locate the phrase 'last reported closing price' in the scenario text.")

    # Take a window of 120 characters after the marker for safety
    window = text[idx: idx + 120]
    # Look for the first dollar amount in this window
    match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", window)
    if not match:
        raise ValueError("Could not find a dollar amount after the closing price marker.")

    return Decimal(match.group(1))


def extract_holders(text: str) -> int:
    """Extract the number of holders of record from the phrase 'there were <num> holders of record'."""
    match = re.search(r"there were\s+([0-9]+)\s+holders of record", text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find the number of holders in the scenario text.")
    return int(match.group(1))


def compute_market_value(price: Decimal, holders: int) -> str:
    value = (price * holders).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return f"$ {value}"


def main():
    parser = argparse.ArgumentParser(description="Compute market value from scenario text.")
    parser.add_argument('--output', required=True, help='Path to write the answer string')
    args = parser.parse_args()

    # Scenario description (as provided in the task statement)
    scenario_text = (
        "part ii item 5 .\n"
        "market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities .\n"
        "price range our common stock trades on the nasdaq global select market under the symbol 201cmktx 201d .\n"
        "the range of closing price information for our common stock , as reported by nasdaq , was as follows : on february 20 , 2015 , the last reported closing price of our common stock on the nasdaq global select market was $ 78.97 .\n"
        "holders there were 28 holders of record of our common stock as of february 20 , 2015 .\n"
        "dividend policy during 2014 , 2013 and 2012 , we paid quarterly cash dividends of $ 0.16 per share , $ 0.13 per share and $ 0.11 per share , respectively .\n"
        "on december 27 , 2012 , we paid a special cash dividend of $ 1.30 per share .\n"
        "in january 2015 , our board of directors approved a quarterly cash dividend of $ 0.20 per share payable on february 26 , 2015 to stockholders of record as of the close of business on february 12 , 2015 .\n"
        "any future declaration and payment of dividends will be at the sole discretion of our board of directors .\n"
        "the board of directors may take into account such matters as general business conditions , our financial results , capital requirements , contractual obligations , legal and regulatory restrictions on the payment of dividends to our stockholders or by our subsidiaries to their respective parent entities , and such other factors as the board of directors may deem relevant .\n"
        "recent sales of unregistered securities securities authorized for issuance under equity compensation plans please see the section entitled 201cequity compensation plan information 201d in item 12. ."
    )

    # Extract the needed information
    price = extract_closing_price(scenario_text)
    holders = extract_holders(scenario_text)

    answer = compute_market_value(price, holders)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()