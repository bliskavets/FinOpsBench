import argparse
import re

SCENARIO_TEXT = """
portion of the death benefits directly from the insurance company and the company receives the remainder of the death benefits .
it is currently expected that minimal cash payments will be required to fund these policies .
the net periodic pension cost for these split-dollar life insurance arrangements was $ 5 million for the years ended december 31 , 2013 , 2012 and 2011 .
the company has recorded a liability representing the actuarial present value of the future death benefits as of the employees 2019 expected retirement date of $ 51 million and $ 58 million as of december 31 , 2013 and december 31 , 2012 , respectively .
deferred compensation plan the company amended and reinstated its deferred compensation plan ( 201cthe plan 201d ) effective june 1 , 2013 to reopen the plan to certain participants .
under the plan , participating executives may elect to defer base salary and cash incentive compensation in excess of 401 ( k ) plan limitations .
participants under the plan may choose to invest their deferred amounts in the same investment alternatives available under the company's 401 ( k ) plan .
the plan also allows for company matching contributions for the following : ( i ) the first 4% ( 4 % ) of compensation deferred under the plan , subject to a maximum of $ 50000 for board officers , ( ii ) lost matching amounts that would have been made under the 401 ( k ) plan if participants had not participated in the plan , and ( iii ) discretionary amounts as approved by the compensation and leadership committee of the board of directors .
defined contribution plan the company and certain subsidiaries have various defined contribution plans , in which all eligible employees may participate .
in the u.s. , the 401 ( k ) plan is a contributory plan .
matching contributions are based upon the amount of the employees 2019 contributions .
the company 2019s expenses for material defined contribution plans for the years ended december 31 , 2013 , 2012 and 2011 were $ 44 million , $ 42 million and $ 48 million , respectively .
beginning january 1 , 2012 , the company may make an additional discretionary 401 ( k ) plan matching contribution to eligible employees .
for the years ended december 31 , 2013 and 2012 , the company made no discretionary matching contributions .
8 .
share-based compensation plans and other incentive plans stock options , stock appreciation rights and employee stock purchase plan the company grants options to acquire shares of common stock to certain employees and to existing option holders of acquired companies in connection with the merging of option plans following an acquisition .
each option granted and stock appreciation right has an exercise price of no less than 100% ( 100 % ) of the fair market value of the common stock on the date of the grant .
the awards have a contractual life of five to fifteen years and vest over two to four years .
stock options and stock appreciation rights assumed or replaced with comparable stock options or stock appreciation rights in conjunction with a change in control of the company only become exercisable if the holder is also involuntarily terminated ( for a reason other than cause ) or quits for good reason within 24 months of a change in control .
the employee stock purchase plan allows eligible participants to purchase shares of the company 2019s common stock through payroll deductions of up to 20% ( 20 % ) of eligible compensation on an after-tax basis .
plan participants cannot purchase more than $ 25000 of stock in any calendar year .
the price an employee pays per share is 85% ( 85 % ) of the lower of the fair market value of the company 2019s stock on the close of the first trading day or last trading day of the purchase period .
the plan has two purchase periods , the first from october 1 through march 31 and the second from april 1 through september 30 .
for the years ended december 31 , 2013 , 2012 and 2011 , employees purchased 1.5 million , 1.4 million and 2.2 million shares , respectively , at purchase prices of $ 43.02 and $ 50.47 , $ 34.52 and $ 42.96 , and $ 30.56 and $ 35.61 , respectively .
the company calculates the value of each employee stock option , estimated on the date of grant , using the black-scholes option pricing model .
the weighted-average estimated fair value of employee stock options granted during 2013 , 2012 and 2011 was $ 9.52 , $ 9.60 and $ 13.25 , respectively , using the following weighted-average assumptions: .
"""

# The question we need to answer: "what was the average share price in 2012"
# From the scenario text, the two purchase prices for 2012 appear in the long sentence that
# lists data for 2013, 2012 and 2011 sequentially. Our strategy is:
# 1. Locate the phrase "at purchase prices of" and capture the six dollar amounts that follow.
# 2. The first pair corresponds to 2013, the second pair (indices 2 and 3) corresponds to 2012, the third pair to 2011.
# 3. Compute the average of the 2012 pair and output it rounded to two decimals as in the original text.

def extract_prices_for_2012(text: str):
    """Extract the two purchase prices related to year 2012 from the scenario text."""
    # Regex to capture exactly six dollar-amounts after the key phrase
    # Example fragment: "at purchase prices of $ 43.02 and $ 50.47 , $ 34.52 and $ 42.96 , and $ 30.56 and $ 35.61"
    pattern = re.compile(
        r"at purchase prices of\s*\$\s*([\d.]+)\s*and\s*\$\s*([\d.]+)\s*,\s*\$\s*([\d.]+)\s*and\s*\$\s*([\d.]+)\s*,\s*and\s*\$\s*([\d.]+)\s*and\s*\$\s*([\d.]+)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find purchase prices in the scenario text.")
    # Groups 3 and 4 correspond to the 2012 prices
    price_2012_a = float(match.group(3))
    price_2012_b = float(match.group(4))
    return price_2012_a, price_2012_b

def compute_average(prices):
    return sum(prices) / len(prices)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    prices_2012 = extract_prices_for_2012(SCENARIO_TEXT)
    average_price = compute_average(prices_2012)
    # Present the answer with two decimal places as in the correct answer
    answer = f"{average_price:.2f}"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()