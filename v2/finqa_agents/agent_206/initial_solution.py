import argparse, textwrap, re

SCENARIO = textwrap.dedent("""
reach in the united states , adding a 1400-person direct sales force , over 300000 merchants and $ 130 billion in annual payments volume .
... (full scenario text omitted for brevity in this comment block) ...
|customer-related intangible assets|$ 977400|
|-|-|
|acquired technology|457000|
|trademarks and trade names|176000|
|covenants-not-to-compete|28640|
|total estimated acquired intangible assets|$ 1639040|
...
The acquired technology has an estimated amortization period of 5 years .
""")


def extract_acquired_technology_value(text: str) -> float:
    """Return the fair value of acquired technology from the markdown table (in thousands)."""
    # Look for a pipe table row that starts with "acquired technology" followed by a numeric value
    match = re.search(r"\|\s*acquired technology\s*\|\s*\$?\s*([\d,]+)\s*\|", text, re.IGNORECASE)
    if not match:
        raise ValueError("Could not find acquired technology value in scenario text.")
    value_str = match.group(1).replace(",", "")
    return float(value_str)


def extract_amortization_period(text: str) -> float:
    """Return the amortization period (in years) for acquired technology."""
    match = re.search(r"acquired technology has an estimated amortization period of\s*([\d.]+)\s*years", text, re.IGNORECASE)
    if not match:
        raise ValueError("Could not find amortization period for acquired technology in scenario text.")
    return float(match.group(1))


def compute_yearly_amortization(value: float, period: float) -> float:
    """Simple straight-line amortization."""
    return value / period


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    value = extract_acquired_technology_value(SCENARIO)
    period = extract_amortization_period(SCENARIO)
    yearly_expense = compute_yearly_amortization(value, period)

    # Write answer as a plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(yearly_expense))


if __name__ == "__main__":
    main()
