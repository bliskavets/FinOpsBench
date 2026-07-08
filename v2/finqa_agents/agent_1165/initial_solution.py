import argparse
import re
import sys

SCENARIO_DESCRIPTION = """
mastercard incorporated notes to consolidated financial statements 2014continued in september 2010 , the company 2019s board of directors authorized a plan for the company to repurchase up to $ 1 billion of its class a common stock in open market transactions .
the company did not repurchase any shares under this plan during 2010 .
as of february 16 , 2011 , the company had completed the repurchase of approximately 0.3 million shares of its class a common stock at a cost of approximately $ 75 million .
note 18 .
share based payment and other benefits in may 2006 , the company implemented the mastercard incorporated 2006 long-term incentive plan , which was amended and restated as of october 13 , 2008 ( the 201cltip 201d ) .
...
----
Table:

||2010|2009|2008|
|-|-|-|-|
|risk-free rate of return|2.7% ( 2.7 % )|2.5% ( 2.5 % )|3.2% ( 3.2 % )|
|expected term ( in years )|6.25|6.17|6.25|
|expected volatility|32.7% ( 32.7 % )|41.7% ( 41.7 % )|37.9% ( 37.9 % )|
|expected dividend yield|0.3% ( 0.3 % )|0.4% ( 0.4 % )|0.3% ( 0.3 % )|
|weighted-average fair value per option granted|$ 84.62|$ 71.03|$ 78.54|
----
"""


def extract_rates(text: str):
    """Return the 2010 and 2009 risk-free rates as floats."""
    # Find the line containing the risk-free rate row
    line = None
    for l in text.splitlines():
        if 'risk-free rate of return' in l.lower():
            line = l
            break
    if line is None:
        raise ValueError('Risk-free rate row not found.')

    # Extract all numbers followed by a percent sign
    numbers = re.findall(r"([0-9]+\.?[0-9]*)\s*%", line)
    if len(numbers) < 2:
        raise ValueError('Could not extract two percentage values.')

    # According to the table layout, the first percentage is 2010, second is 2009
    rate_2010 = float(numbers[0])
    rate_2009 = float(numbers[1])
    return rate_2010, rate_2009


def calculate_percentage_change(new: float, old: float) -> float:
    """Calculate percentage change from old to new."""
    return ((new - old) / old) * 100


def main(output_path: str):
    rate_2010, rate_2009 = extract_rates(SCENARIO_DESCRIPTION)
    change = calculate_percentage_change(rate_2010, rate_2009)
    # We want to express it as an integer percent with no decimals if possible
    if abs(change - round(change)) < 1e-6:
        answer = f"{int(round(change))}%"
    else:
        # keep two decimal places otherwise
        answer = f"{change:.2f}%"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
