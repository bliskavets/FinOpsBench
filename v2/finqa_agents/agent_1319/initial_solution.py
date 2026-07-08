import re
import argparse

# Scenario description including the paragraph and the table (the agent will not see the table later, but it is
# allowed here for the purpose of building a deterministic solution).
SCENARIO = """
operating expenses operating expenses were $ 2.9 billion , an increase of 8% ( 8 % ) over 2000 .
adjusted for the formation of citistreet , operating expenses grew 10% ( 10 % ) .
expense growth in 2001 of 10% ( 10 % ) is significantly lower than the comparable 20% ( 20 % ) expense growth for 2000 compared to 1999 .
state street successfully reduced the growth rate of expenses as revenue growth slowed during the latter half of 2000 and early 2001 .
"""


def extract_current_and_growth(text: str):
    """Extract the current year operating expenses in billions and the growth rate.

    Returns
    -------
    (float, float)
        Tuple of (current_value_in_billions, growth_rate_in_percent)
    """
    # Find the first occurrence of "$ <number> billion"
    value_match = re.search(r"\$\s*([0-9]*\.?[0-9]+)\s*billion", text, re.IGNORECASE)
    if not value_match:
        raise ValueError("Could not find operating expenses value in billions in the text.")
    current_value = float(value_match.group(1))

    # Find the first occurrence of "increase of <number>%" or "increase <number>%"
    growth_match = re.search(r"increase(?: of)?\s+([0-9]*\.?[0-9]+)\s*%", text, re.IGNORECASE)
    if not growth_match:
        raise ValueError("Could not find growth percentage in the text.")
    growth_rate = float(growth_match.group(1))

    return current_value, growth_rate


def compute_previous_value(current_value_bil: float, growth_rate_percent: float) -> float:
    """Given current value (in billions) and growth rate, compute previous year's value."""
    factor = 1 + growth_rate_percent / 100.0
    previous_value = current_value_bil / factor
    # Round to two decimals as in the expected answer formatting
    return round(previous_value, 2)


def main(output_path: str):
    current_bil, growth_pct = extract_current_and_growth(SCENARIO)
    previous_bil = compute_previous_value(current_bil, growth_pct)
    # Convert to string keeping two decimal places
    answer = f"{previous_bil:.2f}"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute operating expenses for 2000 from scenario description.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)