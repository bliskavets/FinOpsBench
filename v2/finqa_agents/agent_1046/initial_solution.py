import argparse
import re
import sys

SCENARIO_DESCRIPTION = """
humana inc .
notes to consolidated financial statements 2014 ( continued ) the total intrinsic value of stock options exercised during 2007 was $ 133.9 million , compared with $ 133.7 million during 2006 and $ 57.8 million during 2005 .
cash received from stock option exercises for the years ended december 31 , 2007 , 2006 , and 2005 totaled $ 62.7 million , $ 49.2 million , and $ 36.4 million , respectively .
total compensation expense related to nonvested options not yet recognized was $ 23.6 million at december 31 , 2007 .
we expect to recognize this compensation expense over a weighted average period of approximately 1.6 years .
restricted stock awards restricted stock awards are granted with a fair value equal to the market price of our common stock on the date of grant .
compensation expense is recorded straight-line over the vesting period , generally three years from the date of grant .
the weighted average grant date fair value of our restricted stock awards was $ 63.59 , $ 54.36 , and $ 32.81 for the years ended december 31 , 2007 , 2006 , and 2005 , respectively .
activity for our restricted stock awards was as follows for the year ended december 31 , 2007 : shares weighted average grant-date fair value .

the fair value of shares vested during the years ended december 31 , 2007 , 2006 , and 2005 was $ 3.4 million , $ 2.3 million , and $ 0.6 million , respectively .
total compensation expense related to nonvested restricted stock awards not yet recognized was $ 44.7 million at december 31 , 2007 .
we expect to recognize this compensation expense over a weighted average period of approximately 1.4 years .
there are no other contractual terms covering restricted stock awards once vested. .
"""

def extract_values(text: str):
    """Extract the weighted average grant-date fair value numbers for 2007 and 2006.
    The sentence pattern is: "the weighted average grant date fair value of our restricted stock awards was $ 63.59 , $ 54.36 , and $ 32.81 for the years ended december 31 , 2007 , 2006 , and 2005 , respectively ."
    We capture the three numbers, knowing the order is 2007, 2006, 2005.
    Returns (value_2007, value_2006)
    """
    pattern = re.compile(r"weighted average grant date fair value of our restricted stock awards was\s*\$\s*([0-9]*\.?[0-9]+)\s*,\s*\$?\s*([0-9]*\.?[0-9]+)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the weighted average grant-date fair value numbers in the text.")
    value_2007 = float(match.group(1))
    value_2006 = float(match.group(2))
    return value_2007, value_2006

def compute_increase(value_2007: float, value_2006: float) -> float:
    """Compute percentage increase from 2006 to 2007"""
    return (value_2007 - value_2006) / value_2006 * 100

def main():
    parser = argparse.ArgumentParser(description="Compute the increase in weighted average grant date fair value between 2006 and 2007.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    value_2007, value_2006 = extract_values(SCENARIO_DESCRIPTION)
    increase_pct = compute_increase(value_2007, value_2006)
    # Round to two decimal places to match expected answer format
    answer = f"{increase_pct:.2f}%"

    # Write answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()