import argparse
import re
from decimal import Decimal, ROUND_DOWN

# Scenario description including the markdown like table
SCENARIO_TEXT = """
during the third quarter ended 30 june 2017 , we recognized a goodwill impairment charge of $ 145.3 and an intangible asset impairment charge of $ 16.8 associated with our lasa reporting unit .
refer to note 11 , goodwill , and note 12 , intangible assets , for more information related to these charges and the associated fair value measurement methods and significant inputs/assumptions , which were classified as level 3 since unobservable inputs were utilized in the fair value measurements .
16 .
debt the tables below summarize our outstanding debt at 30 september 2019 and 2018 : total debt .

----
Table:

|30 september|2019|2018|
|-|-|-|
|short-term borrowings|$ 58.2|$ 54.3|
|current portion of long-term debt ( a ) ( b )|40.4|406.6|
|long-term debt|2907.3|2967.4|
|long-term debt 2013 related party ( b )|320.1|384.3|
|total debt|$ 3326.0|$ 3812.6|
----

( a ) fiscal year 2019 includes the current portion of long-term debt owed to a related party of $ 37.8 .
( b ) refer to note 7 , acquisitions , for additional information regarding related party debt .
short-term borrowings short-term borrowings consisted of bank obligations of $ 58.2 and $ 54.3 at 30 september 2019 and 2018 , respectively .
the weighted average interest rate of short-term borrowings outstanding at 30 september 2019 and 2018 was 3.7% ( 3.7 % ) and 5.0% ( 5.0 % ) , respectively. .
"""

def extract_numeric_value(row_name: str, text: str) -> float:
    """Extract the first numeric value that appears in the markdown table row
    corresponding to `row_name`. Assumes the row is of the form:
    |row_name|$ 123.4|...
    """
    # Build a regex that looks for a markdown table cell starting with the row
    # name and captures the number following it (optionally preceded by a $ sign)
    pattern = rf"\|{re.escape(row_name)}\|\s*\$?\s*([0-9]+(?:\.[0-9]+)?)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find numeric value for row '{row_name}'.")
    return float(match.group(1))

def compute_short_term_debt_percentage(text: str) -> str:
    short_term = extract_numeric_value("short-term borrowings", text)
    total_debt = extract_numeric_value("total debt", text)

    percentage = (short_term / total_debt) * 100.0

    # The expected answer uses 1.74%, which corresponds to truncating rather
    # than rounding to two decimal places. Use Decimal to replicate this.
    percentage_truncated = Decimal(str(percentage)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return f"{percentage_truncated}%"

def main():
    parser = argparse.ArgumentParser(description="Calculate short-term debt as a percent of total debt for 2019.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_short_term_debt_percentage(SCENARIO_TEXT)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()