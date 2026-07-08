import argparse
import re

# Scenario description as provided (without the table)
SCENARIO_TEXT = """
note 12 2013 stock-based compensation during 2013 , 2012 , and 2011 , we recorded non-cash stock-based compensation expense totaling $ 189 million , $ 167 million , and $ 157 million , which is included as a component of other unallocated costs on our statements of earnings .
the net impact to earnings for the respective years was $ 122 million , $ 108 million , and $ 101 million .
as of december 31 , 2013 , we had $ 132 million of unrecognized compensation cost related to nonvested awards , which is expected to be recognized over a weighted average period of 1.5 years .
we received cash from the exercise of stock options totaling $ 827 million , $ 440 million , and $ 116 million during 2013 , 2012 , and 2011 .
in addition , our income tax liabilities for 2013 , 2012 , and 2011 were reduced by $ 158 million , $ 96 million , and $ 56 million due to recognized tax benefits on stock-based compensation arrangements .
stock-based compensation plans under plans approved by our stockholders , we are authorized to grant key employees stock-based incentive awards , including options to purchase common stock , stock appreciation rights , restricted stock units ( rsus ) , performance stock units ( psus ) , or other stock units .
"""

def extract_cash_values(text: str):
    """Extract the cash received from the exercise of stock options for 2013 and 2012.

    Returns
    -------
    tuple
        (cash_2013, cash_2012) as floats
    """
    # Look for the sentence describing the cash received from stock option exercises
    pattern = (
        r"cash from the exercise of stock options totaling\s*\$\s*([0-9,]+)\s*million\s*,\s*\$\s*([0-9,]+)\s*million"
    )
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Unable to locate cash values for 2013 and 2012 in the scenario text.")

    cash_2013_str, cash_2012_str = match.groups()
    # Remove potential thousands separators (commas) and convert to float
    cash_2013 = float(cash_2013_str.replace(",", ""))
    cash_2012 = float(cash_2012_str.replace(",", ""))
    return cash_2013, cash_2012


def compute_ratio(cash_2013: float, cash_2012: float) -> str:
    """Compute the ratio of 2013 cash to 2012 cash rounded to two decimals."""
    if cash_2012 == 0:
        raise ZeroDivisionError("Cash received in 2012 is zero; cannot compute ratio.")
    ratio = cash_2013 / cash_2012
    # Round to two decimal places using standard financial rounding
    ratio_rounded = round(ratio + 1e-9, 2)  # tiny epsilon to avoid cases like 1.879999 -> 1.87
    return f"{ratio_rounded:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of cash received from stock option exercises (2013/2012).")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    cash_2013, cash_2012 = extract_cash_values(SCENARIO_TEXT)
    answer = compute_ratio(cash_2013, cash_2012)

    # Write answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
