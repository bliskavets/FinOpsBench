import argparse, re, json, math, sys, os

def extract_interest_payments(text: str):
    """Extract 2010 and 2009 interest payment values in millions from the scenario text.
    Returns (payment_2010, payment_2009) as floats.
    """
    # We expect a phrase similar to:
    # "interest payments in 2010 , 2009 and 2008 totaled $ 189 million , $ 201 million and $ 228 million , respectively ."
    # We'll capture the first two dollar amounts following the phrase 'interest payments in 2010'

    # Make text lowercase and remove commas inside numbers for robustness
    lower = text.lower().replace(",", "")

    # Regex to find the sentence that starts with 'interest payments in 2010'
    pattern = re.compile(r"interest payments in 2010[^$]*\$\s*(\d+(?:\.\d+)?)\s*million[^$]*\$\s*(\d+(?:\.\d+)?)\s*million")
    m = pattern.search(lower)
    if not m:
        raise ValueError("Could not locate interest payments for 2010 and 2009 in the scenario text.")
    payment_2010 = float(m.group(1))
    payment_2009 = float(m.group(2))
    return payment_2010, payment_2009


def project_payment(payment_2009: float, payment_2010: float) -> float:
    """Project the 2011 interest payment using the same rate of change from 2009→2010 applied to 2010→2011."""
    rate_change = (payment_2010 - payment_2009) / payment_2009  # could be negative
    projected_2011 = payment_2010 * (1 + rate_change)
    # Keep one decimal place as in the reference answer
    return round(projected_2011, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the answer")
    args = parser.parse_args()

    # The scenario description (trimmed to the essential part for easier processing)
    scenario_text = (
        "interest payments in 2010 , 2009 and 2008 totaled $ 189 million , $ 201 million and $ 228 million , respectively ."
    )

    payment_2010, payment_2009 = extract_interest_payments(scenario_text)
    answer = project_payment(payment_2009, payment_2010)

    # Write the answer as string
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
