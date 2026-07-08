import argparse
import re
import sys
from pathlib import Path

def extract_balance(year: int, text: str) -> int:
    """Extract the goodwill balance for the given year from the scenario text.
    The function searches for patterns like
    "balance at december 31 2012|$ 1934232" or
    "balance at december 31 2013|$ 1791809" (table row) or the same with spaces.
    Returns the numeric value as an integer.
    """
    # The number can contain commas and optional dollar sign.
    # Build a regex that is tolerant to optional characters like '$', spaces, commas, parentheses.
    number_pattern = r"[-\d,]+"  # allow minus sign for completeness (not expected here)

    # First, try to capture the value appearing in the markdown table row representation.
    # Example line: |balance at december 31 2012|$ 1934232|
    table_pattern = rf"balance\s+at\s+december\s+31\s+{year}[^\n\d$-]*\$?\s*({number_pattern})"
    match = re.search(table_pattern, text, flags=re.IGNORECASE)

    if not match:
        # Fallback – sometimes the dollar sign is missing in the table cell.
        table_pattern_no_dollar = rf"balance\s+at\s+december\s+31\s+{year}[^\n\d$-]*\|\s*({number_pattern})"
        match = re.search(table_pattern_no_dollar, text, flags=re.IGNORECASE)

    if not match:
        raise ValueError(f"Could not find balance value for {year} in the provided text.")

    value_str = match.group(1).replace(',', '')  # remove thousands separators if present
    return int(value_str)


def compute_percentage_change(start_val: int, end_val: int) -> int:
    """Compute rounded percentage change from start_val to end_val.
    Returns the change rounded to the nearest integer percentage (can be negative).
    """
    change_fraction = (end_val - start_val) / start_val
    percentage = round(change_fraction * 100)
    return int(percentage)


def main():
    scenario_text = """
    note 9 2014goodwill and other intangibles , net goodwill the following table outlines the activity in the carrying value of the company 2019s goodwill , which is all assigned to the company 2019s trading and investing segment ( dollars in thousands ) : .

    ----
    Table:

    ||trading & investing|
    |-| -|
    |balance at december 31 2011|$ 1934232|
    |activity|2014|
    |balance at december 31 2012|1934232|
    |impairment of goodwill|-142423 ( 142423 )|
    |balance at december 31 2013|$ 1791809|
    ----

    goodwill is evaluated for impairment on an annual basis and when events or changes indicate the carrying value of an asset exceeds its fair value and the loss may not be recoverable .
    at december 31 , 2013 and 2012 , the company 2019s trading and investing segment had two reporting units ; market making and retail brokerage .
    at the end of june 2013 , the company decided to exit its market making business .
    based on this decision in the second quarter of 2013 , the company conducted an interim goodwill impairment test for the market making reporting unit , using the expected sale structure of the market making business .
    this structure assumed a shorter period of cash flows related to an order flow arrangement , compared to prior estimates of fair value .
    based on the results of the first step of the goodwill impairment test , the company determined that the carrying value of the market making reporting unit , including goodwill , exceeded the fair value for that reporting unit as of june 30 , 2013 .
    the company proceeded to the second step of the goodwill impairment test to measure the amount of goodwill impairment .
    as a result of the evaluation , it was determined that the entire carrying amount of goodwill allocated to the market making reporting unit was impaired , and the company recognized a $ 142.4 million impairment of goodwill during the second quarter of 2013 .
    for the year ended december 31 , 2013 , the company performed its annual goodwill assessment for the retail brokerage reporting unit , electing to qualitatively assess whether it was more likely than not that the fair value was less than the carrying value .
    as a result of this assessment , the company determined that the first step of the goodwill impairment test was not necessary , and concluded that goodwill was not impaired at december 31 , 2013 .
    at december 31 , 2013 , goodwill is net of accumulated impairment losses of $ 142.4 million related to the trading and investing segment and $ 101.2 million in the balance sheet management segment .
    at december 31 , 2012 , goodwill is net of accumulated impairment losses of $ 101.2 million in the balance sheet management segment. .
    """

    balance_2012 = extract_balance(2012, scenario_text)
    balance_2013 = extract_balance(2013, scenario_text)

    pct_change = compute_percentage_change(balance_2012, balance_2013)

    answer = f"{pct_change}%"  # format as a percentage string

    # Parse CLI arguments for output path.
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True, help="Path to write the answer")
    args = parser.parse_args()

    args.output.write_text(answer, encoding="utf-8")

if __name__ == "__main__":
    main()
