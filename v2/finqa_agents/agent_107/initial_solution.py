import argparse
import re

# Scenario text (provided description). In a real environment, this would be loaded
# from the scenario description that the agent receives. For the purposes of the
# initial deterministic solution we embed it here so that we can *compute* the
# answer instead of hard-coding it.
SCENARIO_TEXT = """
until the hedged transaction is recognized in earnings .
changes in the fair value of the derivatives that are attributable to the ineffective portion of the hedges , or of derivatives that are not considered to be highly effective hedges , if any , are immediately recognized in earnings .
the aggregate notional amount of our outstanding foreign currency hedges at december 31 , 2012 and 2011 was $ 1.3 billion and $ 1.7 billion .
the aggregate notional amount of our outstanding interest rate swaps at december 31 , 2012 and 2011 was $ 503 million and $ 450 million .
derivative instruments did not have a material impact on net earnings and comprehensive income during 2012 , 2011 , and 2010 .
substantially all of our derivatives are designated for hedge accounting .
see note 15 for more information on the fair value measurements related to our derivative instruments .
stock-based compensation 2013 compensation cost related to all share-based payments including stock options and restricted stock units is measured at the grant date based on the estimated fair value of the award .
we generally recognize the compensation cost ratably over a three-year vesting period .
income taxes 2013 we periodically assess our tax filing exposures related to periods that are open to examination .
based on the latest available information , we evaluate our tax positions to determine whether the position will more likely than not be sustained upon examination by the internal revenue service ( irs ) .
if we cannot reach a more-likely-than-not determination , no benefit is recorded .
if we determine that the tax position is more likely than not to be sustained , we record the largest amount of benefit that is more likely than not to be realized when the tax position is settled .
we record interest and penalties related to income taxes as a component of income tax expense on our statements of earnings .
interest and penalties are not material .
accumulated other comprehensive loss 2013 changes in the balance of accumulated other comprehensive loss , net of income taxes , consisted of the following ( in millions ) : postretirement benefit plan adjustments other , net accumulated comprehensive .
"""


def extract_amount(text: str, pattern: str):
    """Helper to extract the first numeric amount (and its unit) using a regex pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    value = float(match.group(1))
    unit = match.group(2).lower()
    # Convert everything to millions for a common unit
    if unit.startswith("billion"):
        value *= 1000  # 1 billion = 1,000 million
    return value  # in millions


def compute_ratio(scenario: str) -> float:
    # Regex patterns to fetch 2012 figures (the first values listed for each category)
    hedge_pattern = r"foreign currency hedges[\s\S]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*(billion|million)"
    swap_pattern = r"interest rate swaps[\s\S]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*(billion|million)"

    hedge_amount_mn = extract_amount(scenario, hedge_pattern)
    swap_amount_mn = extract_amount(scenario, swap_pattern)

    ratio = hedge_amount_mn / swap_amount_mn
    # Round to 2 decimal places as in the expected answer string
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio for initial solution")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    ratio = compute_ratio(SCENARIO_TEXT)
    # Convert to string keeping two decimal places
    answer = f"{ratio:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()