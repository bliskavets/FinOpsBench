import argparse
import re
import json
import sys

# Full scenario description taken from the prompt (it is okay to embed it here since
# "initial_solution.py" is supposed to know the ground-truth environment).
SCENARIO_DESCRIPTION = """
56 / 57 management 2019s discussion and analysis of financial condition and results of operations junior subordinate deferrable interest debentures in june 2005 , we issued $ 100.0 a0million of trust preferred securities , which are reflected on the balance sheet as junior subordinate deferrable interest debentures .
the proceeds were used to repay our revolving credit facility .
the $ 100.0 a0million of junior subordi- nate deferrable interest debentures have a 30-year term ending july 2035 .
they bear interest at a fixed rate of 5.61% ( 5.61 % ) for the first 10 years ending july 2015 .
thereafter , the rate will float at three month libor plus 1.25% ( 1.25 % ) .
the securities are redeemable at par .
restrictive covenants the terms of the 2011 revolving credit facility and certain of our senior unsecured notes include certain restrictions and covenants which may limit , among other things , our ability to pay dividends ( as discussed below ) , make certain types of investments , incur additional indebtedness , incur liens and enter into negative pledge agreements and the disposition of assets , and which require compliance with financial ratios including our minimum tangible net worth , a maximum ratio of total indebtedness to total asset value , a minimum ratio of ebitda to fixed charges and a maximum ratio of unsecured indebtedness to unencumbered asset value .
the dividend restriction referred to above provides that we will not during any time when we are in default , make distributions with respect to common stock or other equity interests , except to enable us to continue to qualify as a reit for federal income tax purposes .
as of december a031 , 2011 and 2010 , we were in compli- ance with all such covenants .
market rate risk we are exposed to changes in interest rates primarily from our floating rate borrowing arrangements .
we use interest rate deriv- ative instruments to manage exposure to interest rate changes .
a a0hypothetical 100 a0basis point increase in interest rates along the entire interest rate curve for 2011 and 2010 , would increase our annual interest cost by approximately $ 12.3 a0million and $ 11.0 a0mil- lion and would increase our share of joint venture annual interest cost by approximately $ 4.8 a0million and $ 6.7 a0million , respectively .
... (rest of narrative omitted for brevity) ...
"""

def extract_interest_increase_values(text: str):
    """Extract the two figures (for 2011 and 2010) that quantify how much the
    annual interest cost would rise due to a 100-basis-point parallel shift.
    Returns a list of the two floats found in millions of dollars.
    """
    # Normalise the text to make the pattern matching easier.
    cleaned = text.lower()
    cleaned = cleaned.replace("\n", " ")
    cleaned = cleaned.replace("a0", "")  # remove artefact "a0"
    cleaned = cleaned.replace("mil- lion", "million")  # join the hyphen-broken word

    # Regex to capture the two dollar amounts preceding the word "million"
    pattern = re.compile(
        r"increase our annual interest cost by approximately \$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*and\s*\$\s*([0-9]+(?:\.[0-9]+)?)",
        re.IGNORECASE,
    )

    match = pattern.search(cleaned)
    if not match:
        raise ValueError("Could not locate the interest-cost increase figures in the scenario description.")

    # Convert captures to floats
    value1 = float(match.group(1))
    value2 = float(match.group(2))
    return [value1, value2]


def compute_average(values):
    """Return the average of a list of numeric values."""
    return sum(values) / len(values) if values else 0.0


def main():
    parser = argparse.ArgumentParser(description="Compute the answer and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    # Step 1: extract the two numbers
    figures = extract_interest_increase_values(SCENARIO_DESCRIPTION)

    # Step 2: compute their average (in millions)
    avg_increase = compute_average(figures)

    # The expected presentation keeps one decimal (e.g., 11.6)
    answer_str = f"{avg_increase:.1f}"

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()