import argparse, re, json, sys, os

def extract_number(pattern: str, text: str) -> float:
    """Helper to extract the first number preceding the pattern (case-insensitive)."""
    # We want to find segments like "$ 19 million ... pattern"
    regex = re.compile(r"\$\s*([\d.]+)\s*million[\s\S]*?" + pattern, re.IGNORECASE)
    m = regex.search(text)
    if not m:
        raise ValueError(f"Could not find number for pattern {pattern}")
    return float(m.group(1))


SCENARIO_TEXT = (
    "tax benefits recognized for stock-based compensation during the years ended december 31 , 2011 , 2010 and 2009 , were $ 16 million , $ 6 million and $ 5 million , respectively .\n"
    "the amount of northrop grumman shares issued before the spin-off to satisfy stock-based compensation awards are recorded by northrop grumman and , accordingly , are not reflected in hii 2019s consolidated financial statements .\n"
    "the company realized tax benefits during the year ended december 31 , 2011 , of $ 2 million from the exercise of stock options and $ 10 million from the issuance of stock in settlement of rpsrs and rsrs .\n"
    "unrecognized compensation expense at december 31 , 2011 there was $ 1 million of unrecognized compensation expense related to unvested stock option awards , which will be recognized over a weighted average period of 1.1 years .\n"
    "in addition , at december 31 , 2011 , there was $ 19 million of unrecognized compensation expense associated with the 2011 rsrs , which will be recognized over a period of 2.2 years ; $ 10 million of unrecognized compensation expense associated with the rpsrs converted as part of the spin-off , which will be recognized over a weighted average period of one year ; and $ 18 million of unrecognized compensation expense associated with the 2011 rpsrs which will be recognized over a period of 2.0 years .\n"
    "stock options the compensation expense for the outstanding converted stock options was determined at the time of grant by northrop grumman .\n"
    "there were no additional options granted during the year ended december 31 , 2011 .\n"
    "the fair value of the stock option awards is expensed on a straight-line basis over the vesting period of the options .\n"
    "the fair value of each of the stock option award was estimated on the date of grant using a black-scholes option pricing model based on the following assumptions : dividend yield 2014the dividend yield was based on northrop grumman 2019s historical dividend yield level .\n"
    "volatility 2014expected volatility was based on the average of the implied volatility from traded options and the historical volatility of northrop grumman 2019s stock .\n"
    "risk-free interest rate 2014the risk-free rate for periods within the contractual life of the stock option award was based on the yield curve of a zero-coupon u.s .\n"
    "treasury bond on the date the award was granted with a maturity equal to the expected term of the award .\n"
    "expected term 2014the expected term of awards granted was derived from historical experience and represents the period of time that awards granted are expected to be outstanding .\n"
    "a stratification of expected terms based on employee populations ( executive and non-executive ) was considered in the analysis .\n"
    "the following significant weighted-average assumptions were used to value stock options granted during the years ended december 31 , 2010 and 2009: ."
)


def compute_answer(text: str) -> str:
    # Extract unrecognized compensation expense numbers
    rsrs_amount = extract_number(r"rsrs", text)
    # Specifically for rpsrs converted as part of spin-off
    rpsrs_pattern = r"rpsrs converted"
    rpsrs_amount = extract_number(rpsrs_pattern, text)

    ratio = rsrs_amount / rpsrs_amount
    # As per question they expect one decimal place (1.9)
    return f"{ratio:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    answer = compute_answer(SCENARIO_TEXT)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
