import re, argparse, json, sys, textwrap

def extract_wti_prices(text: str):
    """Return a dict {2011: float, 2010: float, 2009: float} for WTI row."""
    # Remove newlines inside the markdown table to ease regex matching
    compact = text.replace("\n", " ")
    # Regex to capture three numeric columns in order 2011 2010 2009
    # The pattern tries to be tolerant to optional $ sign and spacing
    pattern = re.compile(r"wti crude oil .*?\$?\s*([0-9]+(?:\.[0-9]+)?)\s*\|?\s*\$?\s*([0-9]+(?:\.[0-9]+)?)\s*\|?\s*\$?\s*([0-9]+(?:\.[0-9]+)?)",
                         re.IGNORECASE)
    match = pattern.search(compact)
    if not match:
        raise ValueError("Could not locate WTI crude oil prices in the scenario text.")
    price_2011, price_2010, price_2009 = map(float, match.groups())
    return {2011: price_2011, 2010: price_2010, 2009: price_2009}

def compute_percentage_increase(old: float, new: float, decimals: int = 1):
    increase = (new - old) / old * 100
    # Round to required decimals
    return round(increase, decimals)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Full scenario text (omitted lines for brevity; only need the portion containing the table)
    scenario_text = textwrap.dedent("""
    a significant portion of our natural gas production in the lower 48 states of the u.s .
    is sold at bid-week prices or first-of-month indices relative to our specific producing areas .
    ...
    ----
    Table:

    |benchmark|2011|2010|2009|
    |-|-|-|-|
    |wti crude oil ( dollars per bbl )|$ 95.11|$ 79.61|$ 62.09|
    |western canadian select ( dollars per bbl ) ( a )|77.97|65.31|52.13|
    |aeco natural gas sales index ( dollars per mmbtu ) ( b )|$ 3.68|$ 3.89|$ 3.49|
    ----
    """)

    prices = extract_wti_prices(scenario_text)
    pct_increase = compute_percentage_increase(prices[2009], prices[2011])

    answer = f"{pct_increase}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()