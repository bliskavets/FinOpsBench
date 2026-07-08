import argparse, re, json, sys, math, textwrap

def extract_percentage_and_price(text: str):
    """Extract the first occurrence of a percentage (like 26%) that is followed
    later in the same sentence (or the next few words) by a dollar amount (like
    $ 142.4 million). Returns (percentage, price) as floats or raises ValueError.
    """
    # A fairly strict regex: percentage number followed by optional spaces and %, then
    # later a $ sign with a number. We use a non-greedy match between the two groups
    # to keep them in the same sentence.
    pattern = re.compile(r"(\d+(?:\.\d+)?)\s*%[^$]{0,120}?\$\s*([0-9,.]+)", re.IGNORECASE | re.DOTALL)
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate percentage and price in the provided scenario text.")
    perc_str, price_str = m.groups()
    percentage = float(perc_str.replace(',', ''))
    price = float(price_str.replace(',', ''))
    return percentage, price

# The scenario description is embedded here exactly as provided (no table needed).
SCENARIO_TEXT = textwrap.dedent("""
administrative fees , which increased $ 5.8 million to $ 353.9 million , are generally offset by related operating expenses that are incurred to provide services to the funds and their investors .
our largest expense , compensation and related costs , increased $ 18.4 million or 2.3% ( 2.3 % ) from 2007 .
this increase includes $ 37.2 million in salaries resulting from an 8.4% ( 8.4 % ) increase in our average staff count and an increase of our associates 2019 base salaries at the beginning of the year .
at december 31 , 2008 , we employed 5385 associates , up 6.0% ( 6.0 % ) from the end of 2007 , primarily to add capabilities and support increased volume-related activities and other growth over the past few years .
over the course of 2008 , we slowed the growth of our associate base from earlier plans and the prior year .
we also reduced our annual bonuses $ 27.6 million versus the 2007 year in response to unfavorable financial market conditions that negatively impacted our operating results .
...
on january 20 , 2010 , we purchased a 26% ( 26 % ) equity interest in uti asset management company and an affiliate for $ 142.4 million .
... (remaining scenario omitted for brevity) ...
""")


def compute_enterprise_value(text: str) -> float:
    """Compute total enterprise value using percentage stake and price paid."""
    percentage, price = extract_percentage_and_price(text)
    if percentage == 0:
        raise ValueError("Percentage stake extracted is zero, cannot divide.")
    enterprise_value = price / (percentage / 100.0)
    return enterprise_value


def main():
    parser = argparse.ArgumentParser(description="Compute total enterprise value from scenario text.")
    parser.add_argument("--output", required=True, help="Path to write the answer string to.")
    args = parser.parse_args()

    value = compute_enterprise_value(SCENARIO_TEXT)
    # Round to 2 decimal places as in the provided answer example.
    answer_str = f"{value:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
