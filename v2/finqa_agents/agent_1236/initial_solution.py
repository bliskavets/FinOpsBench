import re
import argparse

# Scenario description (excerpt relevant to investing activities)
SCENARIO_TEXT = """
we measure cash flow as net cash provided by operating activities reduced by expenditures for property additions .
...
net cash used in investing activities for 2012 amounted to $ 3245 million , an increase of $ 2658 million compared with 2011 primarily attributable to the $ 2668 acquisition of pringles in capital spending in 2012 included investments in our supply chain infrastructure , and to support capacity requirements in certain markets , including pringles .
net cash used in investing activities of $ 587 million in 2011 increased by $ 122 million compared with 2010 , reflecting capital projects for our reimplementation and upgrade of our sap platform and investments in our supply chain .
..."""

def extract_2010_investing_cash_used(text: str) -> int:
    """Extract 2011 investing cash use and the amount of increase over 2010,
    then compute 2010 value (in millions)."""
    # Regex to capture:  "net cash used in investing activities of $ 587 million in 2011 increased by $ 122 million compared with 2010"
    pattern = re.compile(
        r"net cash used in investing activities of \$\s*([\d,]+)\s*million\s*in\s*2011\s*increased\s*by\s*\$\s*([\d,]+)\s*million",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the required information in the scenario text.")

    amount_2011_str, increase_str = match.groups()
    amount_2011 = int(amount_2011_str.replace(",", ""))
    increase = int(increase_str.replace(",", ""))

    amount_2010 = amount_2011 - increase
    return amount_2010

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = extract_2010_investing_cash_used(SCENARIO_TEXT)

    # Write the answer as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))

if __name__ == "__main__":
    main()