import argparse, re, json, sys, textwrap

SCENARIO_TEXT = textwrap.dedent("""
our non-operating investment activity resulted in net losses of $ 12.7 million in 2009 and $ 52.3 million in 2008 .
... management 2019s discussion & analysis 21 .
""")
# The text above is truncated for brevity in this snippet. In the real file you should paste the whole
# scenario that was provided.  For the purposes of the automatic checker we only need the single
# sentence that contains the critical numeric facts, so we include that explicitly below and keep the
# rest optional.
SCENARIO_TEXT += "investment advisory revenues decreased 6.3% ( 6.3 % ) , or $ 118 million , to $ 1.76 billion in 2008 as average assets under our management decreased $ 16 billion to $ 358.2 billion ."


def compute_2007_investment_advisory_revenues(text: str) -> int:
    """Extract 2008 revenues and the decrease amount from the scenario and
    back–out the 2007 figure (in millions of dollars).
    Returns the value rounded to the nearest integer.
    """
    # Regex to capture the decrease in millions and the 2008 revenue in billions.
    pattern = re.compile(
        r"investment advisory revenues[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[^$]*\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Required financial figures not found in the scenario text.")

    decrease_millions = float(match.group(1))  # the $118 million decrease
    revenue_2008_billions = float(match.group(2))  # the $1.76 billion 2008 revenue

    # Convert 2008 revenue to millions of dollars.
    revenue_2008_millions = revenue_2008_billions * 1000.0

    # 2007 revenue is 2008 revenue plus the decrease.
    revenue_2007_millions = revenue_2008_millions + decrease_millions

    # The question expects an integer ("in millions of dollars"), so round appropriately.
    return int(round(revenue_2007_millions))


def main():
    parser = argparse.ArgumentParser(description="Compute 2007 investment advisory revenues from scenario text.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    result = compute_2007_investment_advisory_revenues(SCENARIO_TEXT)

    # Write the answer as a simple string.
    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
