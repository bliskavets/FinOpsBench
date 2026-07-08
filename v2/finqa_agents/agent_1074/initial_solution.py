import argparse, re, sys, textwrap

def extract_dividend_yield_2010(scenario: str) -> float:
    """Parse scenario text and return the 2010 dividend yield as a percentage (e.g. 0.7 for 0.7%)."""
    # Locate the table line that starts with '|dividend yield'
    pattern = re.compile(r"^\|\s*dividend\s+yield\s*\|([^|]+)\|", re.IGNORECASE | re.MULTILINE)
    m = pattern.search(scenario)
    if not m:
        raise ValueError("Dividend yield row not found in scenario description")
    cell = m.group(1).strip()
    # The cell looks like '0.7% ( 0.7 % )' – grab the first number
    num_match = re.search(r"([0-9]*\.?[0-9]+)\s*%", cell)
    if not num_match:
        raise ValueError("Could not parse dividend yield percentage from cell: " + cell)
    return float(num_match.group(1))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario text (only the relevant excerpt – in a real setting this would come from a file or API)
    scenario_text = textwrap.dedent("""
    the weighted average fair value of options granted during 2010 , 2009 and 2008 was estimated to be $ 7.84 , $ 7.18 and $ 3.84 , respectively , using the black-scholes option pricing model with the assumptions below: .

    ----
    Table:

    ||2010|2009|2008|
    |-| -|-|-|
    |risk free interest rate|1.1% ( 1.1 % )|2.3% ( 2.3 % )|2.8% ( 2.8 % )|
    |volatility|35.6% ( 35.6 % )|35.0% ( 35.0 % )|26.0% ( 26.0 % )|
    |dividend yield|0.7% ( 0.7 % )|1.0% ( 1.0 % )|1.0% ( 1.0 % )|
    |weighted average expected life ( years )|4.4|5.0|5.3|
    ----
    """)

    dividend_yield_pct = extract_dividend_yield_2010(scenario_text)
    stock_price = 22.97  # as specified in the question
    dividend_per_share = stock_price * (dividend_yield_pct / 100.0)

    # Round to 2 decimals as in the expected answer
    answer = f"{dividend_per_share:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
