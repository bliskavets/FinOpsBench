import re
import argparse

SCENARIO = r"""
part ii , item 7 until maturity , effectively making this a us dollar denominated debt on which schlumberger will pay interest in us dollars at a rate of 4.74% ( 4.74 % ) .
the proceeds from these notes were used to repay commercial paper borrowings .
0160 on april 20 , 2006 , the schlumberger board of directors approved a share repurchase program of up to 40 million shares of common stock to be acquired in the open market before april 2010 , subject to market conditions .
this program was completed during the second quarter of 2008 .
on april 17 , 2008 , the schlumberger board of directors approved an $ 8 billion share repurchase program for shares of schlumberger common stock , to be acquired in the open market before december 31 , 2011 , of which $ 1.43 billion had been repurchased as of december 31 , 2009 .
the following table summarizes the activity under these share repurchase programs during 2009 , 2008 and ( stated in thousands except per share amounts and prices ) total cost of shares purchased total number of shares purchased average price paid per share .

----
Table:

||total cost of shares purchased|total number of shares purchased|average price paid per share|
|-|-|-|-|
|2009|$ 500097|7825.0|$ 63.91|
|2008|$ 1818841|21064.7|$ 86.35|
|2007|$ 1355000|16336.1|$ 82.95|
----

0160 cash flow provided by operations was $ 5.3 billion in 2009 , $ 6.9 billion in 2008 and $ 6.3 billion in 2007 .
the decline in cash flow from operations in 2009 as compared to 2008 was primarily driven by the decrease in net income experienced in 2009 and the significant pension plan contributions made during 2009 , offset by an improvement in working capital requirements .
"""

# Regular expression to capture the year and the average price paid per share
ROW_REGEX = re.compile(r"\|(\d{4})\|[^|]*\|[^|]*\|\$\s*([\d.]+)")


def extract_average_prices(text):
    """Parse the markdown-like table and return a mapping year -> average price (float)."""
    prices = {}
    for match in ROW_REGEX.finditer(text):
        year = int(match.group(1))
        price = float(match.group(2))
        prices[year] = price
    return prices


def compute_percentage_decrease(start_price, end_price):
    """Return percent change from start_price to end_price, rounded to nearest integer."""
    change = (end_price - start_price) / start_price * 100
    # Round to nearest integer
    return int(round(change))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    prices = extract_average_prices(SCENARIO)

    price_2007 = prices[2007]
    price_2009 = prices[2009]

    pct_change = compute_percentage_decrease(price_2007, price_2009)

    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
