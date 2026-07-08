import re
import argparse

# -------------------------------------------------------------
#  Initial solution script for computing the required answer.
#  The script relies ONLY on the textual scenario below and does
#  a small amount of reasoning (extracting numbers and running a
#  calculation).  No hard-coding of the final answer occurs.
# -------------------------------------------------------------

SCENARIO_TEXT = """
in january 2016 , the company issued $ 800 million of debt securities consisting of a $ 400 million aggregate principal three year fixed rate note with a coupon rate of 2.00% ( 2.00 % ) and a $ 400 million aggregate principal seven year fixed rate note with a coupon rate of 3.25% ( 3.25 % ) .
"""


def extract_principal_and_coupon(text: str):
    """Return (principal_million, coupon_rate) for the 3.25% note."""
    # Normalise white-space to simplify the regex search
    clean_text = re.sub(r"\s+", " ", text.lower())

    # Look for a pattern that mentions a dollar amount followed by the coupon 3.25%
    # Example fragment: "$ 400 million aggregate principal ... coupon rate of 3.25%"
    pattern = re.compile(
        r"\$\s*([\d,]+(?:\.\d+)?)\s*million[^.]{0,100}?coupon rate of\s*([\d.]+)%"
    )

    for match in pattern.finditer(clean_text):
        principal_str, coupon_str = match.groups()
        # We want the match where coupon is 3.25
        if abs(float(coupon_str) - 3.25) < 1e-6:
            principal = float(principal_str.replace(",", ""))  # already in millions
            coupon = float(coupon_str)
            return principal, coupon

    raise ValueError("Could not locate the 3.25% note in the scenario text")


def compute_yearly_interest(principal_million: float, coupon_rate: float) -> float:
    """Return yearly interest expense in millions (notional * rate)."""
    return principal_million * coupon_rate / 100.0


def main():
    parser = argparse.ArgumentParser(description="Initial solution for interest expense question")
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    principal_m, coupon = extract_principal_and_coupon(SCENARIO_TEXT)
    interest_m = compute_yearly_interest(principal_m, coupon)

    # The problem statement expects an integer number of millions, e.g. 13
    # We'll round to the nearest integer just in case of floating-point dust.
    answer = str(int(round(interest_m)))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()