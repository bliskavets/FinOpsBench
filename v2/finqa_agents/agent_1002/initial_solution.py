import argparse
import re
import sys

# Full scenario text provided in the statement
SCENARIO_TEXT = """
humana inc .
notes to consolidated financial statements 2014 ( continued ) the grant-date fair value of the award will be estimated using option-pricing models .
in addition , certain tax effects of stock option exercises will be reported as a financing activity rather than an operating activity in the statements of cash flows .
we adopted sfas 123r on january 1 , 2006 under the retrospective transition method using the black-scholes pricing model .
the effect of expensing stock options under a fair value approach using the black-scholes pricing model on diluted earnings per common share for the years ended december 31 , 2005 , 2004 and 2003 is disclosed on page 69 .
in addition , the classification of cash inflows from any excess tax benefit associated with exercising stock options will change from an operating activity to a financing activity in the consolidated statements of cash flows with no impact on total cash flows .
we estimate the impact of this change in classification will decrease operating cash flows ( and increase financing cash flows ) by approximately $ 15.5 million in 2005 , $ 3.7 million in 2004 , and $ 15.2 million in 2003 .
stock option expense after adopting sfas 123r is not expected to be materially different than our pro forma disclosure on page 69 and is dependent on levels of stock options granted during 2006 .
3 .
acquisitions in january 2006 , our commercial segment reached an agreement to acquire cha service company , or cha health , a health plan serving employer groups in kentucky , for cash consideration of approximately $ 60.0 million plus any excess statutory surplus .
this transaction , which is subject to regulatory approval , is expected to close effective in the second quarter of 2006 .
on december 20 , 2005 , our commercial segment acquired corphealth , inc. , or corphealth , a behavioral health care management company , for cash consideration of approximately $ 54.2 million , including transaction costs .
this acquisition allows humana to integrate coverage of medical and behavior health benefits .
net tangible assets acquired of $ 6.0 million primarily consisted of cash and cash equivalents .
the purchase price exceeded the estimated fair value of the net tangible assets acquired by approximately $ 48.2 million .
we preliminarily allocated this excess purchase price to other intangible assets of $ 8.6 million and associated deferred tax liabilities of $ 3.2 million , and non-deductible goodwill of $ 42.8 million .
the other intangible assets , which consist primarily of customer contracts , have a weighted average useful life of 14.7 years .
the allocation is subject to change pending completion of the valuation by a third party valuation specialist firm assisting us in evaluating the fair value of the assets acquired .
on february 16 , 2005 , our government segment acquired careplus health plans of florida , or careplus , as well as its affiliated 10 medical centers and pharmacy company .
careplus provides medicare advantage hmo plans and benefits to medicare advantage members in miami-dade , broward and palm beach counties .
this acquisition enhances our medicare market position in south florida .
we paid approximately $ 444.9 million in cash , including transaction costs .
we financed the transaction with $ 294.0 million of borrowings under our credit agreement and $ 150.9 million of cash on hand .
the purchase price is subject to a balance sheet settlement process with a nine month claims run-out period .
this settlement , which will be reflected as an adjustment to goodwill , is not expected to be material .
the fair value of the acquired tangible assets ( assumed liabilities ) consisted of the following: .
"""

# Regular expression to capture the December 20, 2005 acquisition section
pattern = re.compile(
    r"on\s+december\s+20\s*,\s*2005.*?for\s+cash\s+consideration\s+of\s+approximately\s*\$\s*([0-9]*\.?[0-9]+)\s*million.*?net\s+tangible\s+assets\s+acquired\s+of\s*\$\s*([0-9]*\.?[0-9]+)\s*million",
    re.IGNORECASE | re.DOTALL,
)

match = pattern.search(SCENARIO_TEXT)
if not match:
    sys.stderr.write("Failed to locate required financial figures in scenario text.\n")
    sys.exit(1)

purchase_price_millions = float(match.group(1))
net_assets_millions = float(match.group(2))

# Calculate the percentage
percentage = (net_assets_millions / purchase_price_millions) * 100
# Round to one decimal place as shown in the provided answer format
percentage_formatted = f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_formatted)


if __name__ == "__main__":
    main()