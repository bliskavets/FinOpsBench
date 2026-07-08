import re
import argparse

scenario_text = """
table of contents index to financial statements item 3 .
legal proceedings .
item 4 .
mine safety disclosures .
not applicable .
part ii price range our common stock trades on the nasdaq global select market under the symbol 201cmktx 201d .
the range of closing price information for our common stock , as reported by nasdaq , was as follows : on february 16 , 2012 , the last reported closing price of our common stock on the nasdaq global select market was $ 32.65 .
holders there were 41 holders of record of our common stock as of february 16 , 2012 .
dividend policy we initiated a regular quarterly dividend in the fourth quarter of 2009 .
during 2010 and 2011 , we paid quarterly cash dividends of $ 0.07 per share and $ 0.09 per share , respectively .
in january 2012 , our board of directors approved a quarterly cash dividend of $ 0.11 per share payable on march 1 , 2012 to stockholders of record as of the close of business on february 16 , 2012 .
any future declaration and payment of dividends will be at the sole discretion of the company 2019s board of directors .
the board of directors may take into account such matters as general business conditions , the company 2019s financial results , capital requirements , contractual , legal , and regulatory restrictions on the payment of dividends to the company 2019s stockholders or by the company 2019s subsidiaries to the parent and any such other factors as the board of directors may deem relevant .
recent sales of unregistered securities item 5 .
market for registrant 2019s common equity , related stockholder matters and issuer purchases of equity securities. .
"""

def extract_dividend_amount(text: str) -> float:
    """Extract the most recent per-share dividend amount expressed as a dollar figure."""
    # Search for the pattern "$ 0.xx" that is declared as a dividend per share approved in 2012
    # We assume the latest numeric value before the word "per share" that is in a sentence mentioning "dividend" is the one we need
    pattern = re.compile(r"\$\s*(\d+\.\d{2})\s*per share", re.IGNORECASE)
    candidates = []
    for match in pattern.finditer(text):
        # capture the number and the surrounding sentence for context
        number = float(match.group(1))
        start_sent = text.rfind('.', 0, match.start()) + 1
        end_sent = text.find('.', match.end())
        sentence = text[start_sent:end_sent]
        if "dividend" in sentence.lower():
            candidates.append((number, match.start()))
    if not candidates:
        raise ValueError("Dividend amount not found")
    # take the last occurring candidate (most recent)
    candidates.sort(key=lambda x: x[1])
    return candidates[-1][0]

def extract_number_of_holders(text: str) -> int:
    """Extract the number of holders of record from the text."""
    pattern = re.compile(r"(\d+)\s+holders? of record", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Number of holders not found")
    return int(match.group(1))

def compute_total_dividend(text: str) -> float:
    per_share = extract_dividend_amount(text)
    holders = extract_number_of_holders(text)
    total = per_share * holders
    return round(total, 2)

def format_currency(value: float) -> str:
    return f"$ {value:.2f}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    total_dividend = compute_total_dividend(scenario_text)
    answer = format_currency(total_dividend)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
