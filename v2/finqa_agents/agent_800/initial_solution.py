import argparse
import re

SCENARIO_TEXT = """
republic services , inc .
notes to consolidated financial statements 2014 ( continued ) 12 .
share repurchases and dividends share repurchases share repurchase activity during the years ended december 31 , 2018 and 2017 follows ( in millions except per share amounts ) : .

----
Table:

||2018|2017|
|-|-|-|
|number of shares repurchased|10.7|9.6|
|amount paid|$ 736.9|$ 610.7|
|weighted average cost per share|$ 69.06|$ 63.84|
----

as of december 31 , 2018 , there were no repurchased shares pending settlement .
in october 2017 , our board of directors added $ 2.0 billion to the existing share repurchase authorization that now extends through december 31 , 2020 .
share repurchases under the program may be made through open market purchases or privately negotiated transactions in accordance with applicable federal securities laws .
while the board of directors has approved the program , the timing of any purchases , the prices and the number of shares of common stock to be purchased will be determined by our management , at its discretion , and will depend upon market conditions and other factors .
the share repurchase program may be extended , suspended or discontinued at any time .
as of december 31 , 2018 , the remaining authorized purchase capacity under our october 2017 repurchase program was $ 1.1 billion .
dividends in october 2018 , our board of directors approved a quarterly dividend of $ 0.375 per share .
cash dividends declared were $ 468.4 million , $ 446.3 million and $ 423.8 million for the years ended december 31 , 2018 , 2017 and 2016 , respectively .
as of december 31 , 2018 , we recorded a quarterly dividend payable of $ 121.0 million to shareholders of record at the close of business on january 2 , 2019 .
13 .
earnings per share basic earnings per share is computed by dividing net income attributable to republic services , inc .
by the weighted average number of common shares ( including vested but unissued rsus ) outstanding during the period .
diluted earnings per share is based on the combined weighted average number of common shares and common share equivalents outstanding , which include , where appropriate , the assumed exercise of employee stock options , unvested rsus and unvested psus at the expected attainment levels .
we use the treasury stock method in computing diluted earnings per share. .
"""

def extract_dividend_values(text: str):
    """Return a list with the three dividend numbers (in millions) for 2018-2016."""
    
    # 1️⃣  Locate the sentence that starts with "cash dividends declared"
    lower_txt = text.lower()
    start_idx = lower_txt.find("cash dividends declared")
    if start_idx == -1:
        raise ValueError("Could not locate dividend information in the scenario text.")

    # Collect characters until the next period. This safely grabs the whole sentence even
    # if it spans multiple new-lines.
    end_idx = text.find('.', start_idx)
    if end_idx == -1:
        end_idx = len(text)

    sentence = text[start_idx:end_idx]

    # 2️⃣  Extract all numbers that are expressed as  " $ <number> million"
    amounts_str = re.findall(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", sentence, flags=re.IGNORECASE)
    if len(amounts_str) < 3:
        # If the regex missed something, fall back to a simpler pattern that just grabs numbers
        amounts_str = re.findall(r"([0-9]+(?:\.[0-9]+)?)", sentence)

    if len(amounts_str) < 3:
        raise ValueError("Expected at least three dividend figures but found fewer than 3.")

    # The first three correspond to 2018, 2017, 2016 respectively per the wording "respectively"
    dividends_millions = list(map(float, amounts_str[:3]))
    return dividends_millions


def main():
    parser = argparse.ArgumentParser(description="Compute total cash dividend declared from 2016 to 2018.")
    parser.add_argument("--output", required=True, help="Output file to write the answer")
    args = parser.parse_args()

    dividends = extract_dividend_values(SCENARIO_TEXT)
    total_dividends = sum(dividends)  # still in millions

    # Preserve single decimal place (as in 1338.5) without superfluous zeros
    answer = ("{:.1f}" if total_dividends % 1 else "{:.0f}").format(total_dividends)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
