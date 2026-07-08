import argparse
import re

SCENARIO = """
our initial estimate of fraud losses , fines and other charges on our understanding of the rules and operating regulations published by the networks and preliminary communications with the networks .
we have now reached resolution with and made payments to the networks , resulting in charges that were less than our initial estimates .
the primary difference between our initial estimates and the final charges relates to lower fraud related costs attributed to this event than previously expected .
the following table reflects the activity in our accrual for fraud losses , fines and other charges for the twelve months ended may 31 , 2013 ( in thousands ) : .

----
Table:

|balance at may 31 2012|$ 67436|
|-|-|
|adjustments|-31781 ( 31781 )|
|subtotal|35655|
|payments|-35655 ( 35655 )|
|balance at may 31 2013|$ 2014|
----
"""

def extract_number(pattern: str, text: str) -> int:
    """Extracts the first integer captured by the given regex *pattern* in *text*.
    Returns the integer value. Raises ValueError if the pattern is not found.
    """
    match = re.search(pattern, text, flags=re.I)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # remove commas, possible spaces
    number_str = match.group(1).replace(",", "").strip()
    return int(number_str)

def compute_percentage_paid(scenario_text: str) -> float:
    """Computes the percentage of the beginning balance that was paid in cash."""
    # pattern for beginning balance (May 31 2012)
    balance_pattern = r"\|balance at may 31 2012\|\s*\$?\s*([\d,]+)"
    beginning_balance = extract_number(balance_pattern, scenario_text)

    # pattern for payments row – capture the signed integer (e.g., -35655)
    payments_pattern = r"\|payments\|\s*(-?[\d,]+)"
    payments_value = extract_number(payments_pattern, scenario_text)

    cash_paid = abs(payments_value)

    percentage = (cash_paid / beginning_balance) * 100
    return percentage

def format_percentage(value: float) -> str:
    """Formats the percentage with one decimal place and appends a percent sign."""
    return f"{value:.1f}%"

def main():
    parser = argparse.ArgumentParser(description="Compute portion of beginning balance paid in cash.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    percentage = compute_percentage_paid(SCENARIO)
    answer_str = format_percentage(percentage)

    with open(args.output, "w") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()