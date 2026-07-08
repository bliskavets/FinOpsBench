import argparse
import re
import math

# Scenario description provided (excerpt relevant for parsing)
SCENARIO_TEXT = (
    "long-term debt at december 31 , 2008 and december 31 , 2007 includes $ 24060 million and $ 23756 million , respectively , "
    "of junior subordinated debt ."
)

def extract_junior_subordinated_debt_amounts(text: str):
    """Extract the two numbers that correspond to 2008 and 2007 junior subordinated debt."""
    # Regular expression to capture the two dollar amounts that precede the word "million"
    match = re.search(r"includes \$\s*([0-9,]+)\s*million and \$\s*([0-9,]+)\s*million", text)
    if not match:
        raise ValueError("Could not find the junior subordinated debt amounts in the scenario text.")

    amount_2008 = int(match.group(1).replace(",", ""))
    amount_2007 = int(match.group(2).replace(",", ""))
    return amount_2008, amount_2007


def calculate_ratio_2007_to_2008(amount_2008: int, amount_2007: int) -> str:
    """Return the ratio of 2007 amount to 2008 amount, truncated to two decimal places as a string."""
    if amount_2008 == 0:
        raise ZeroDivisionError("The 2008 amount is zero, cannot divide by zero.")
    ratio = amount_2007 / amount_2008
    # Truncate (not round) to two decimal places to match the expected answer formatting
    truncated_ratio = math.floor(ratio * 100) / 100
    return f"{truncated_ratio:.2f}"


def main(output_path: str):
    amount_2008, amount_2007 = extract_junior_subordinated_debt_amounts(SCENARIO_TEXT)
    result = calculate_ratio_2007_to_2008(amount_2008, amount_2007)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ratio of junior subordinated debt for 2007 to 2008.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
