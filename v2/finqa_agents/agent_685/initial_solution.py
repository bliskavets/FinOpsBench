import argparse, re, sys, textwrap

def extract_amount(text: str, keyword: str) -> float:
    """Extract the first amount (in billions) that appears in the text near the keyword.
    Returns the numeric value as float or raises ValueError."""
    # We will take a window of 120 characters around every appearance of the keyword
    pattern = re.compile(keyword, re.IGNORECASE)
    for m in pattern.finditer(text):
        start = max(0, m.start() - 120)
        end = min(len(text), m.end() + 120)
        window = text[start:end]
        # search for $ XX (or XXX) billion inside that window
        amt_match = re.search(r"\$\s*([\d,]+(?:\.\d+)?)\s*billion", window, re.IGNORECASE)
        if amt_match:
            # Remove commas and convert
            return float(amt_match.group(1).replace(',', ''))
    raise ValueError(f"Could not find amount for keyword '{keyword}'")


def main(output_path: str):
    scenario_description = textwrap.dedent("""
    the goldman sachs group , inc .
    and subsidiaries management 2019s discussion and analysis 2030 total aus net inflows/ ( outflows ) for 2014 includes $ 19 billion of fixed income asset inflows in connection with our acquisition of deutsche asset & wealth management 2019s stable value business and $ 6 billion of liquidity products inflows in connection with our acquisition of rbs asset management 2019s money market funds .
    the table below presents our average monthly assets under supervision by asset class .
    average for the year ended december $ in billions 2016 2015 2014 .
    """)

    # Extract the two relevant numbers
    fixed_income_inflows = extract_amount(scenario_description, "fixed income asset inflows")
    liquidity_inflows = extract_amount(scenario_description, "liquidity products inflows")

    # Compare
    answer = "yes" if fixed_income_inflows > liquidity_inflows else "no"

    # Write answer
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)
