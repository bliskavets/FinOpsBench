import re, argparse, json, sys, math, textwrap

def extract_rental_expenses(text: str):
    """Return dict year->expense (float) extracted from the sentence about rental expense"""
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)
    # Look for pattern: rental expense , net of sublease income , was $ 254 million in 2005 , $ 217 million in 2004
    # We'll capture all "$ number million in year" after the phrase "rental expense".
    rental_pattern = re.compile(r"rental expense[^.]*?was([^.]*)\.", re.IGNORECASE)
    m = rental_pattern.search(text)
    if not m:
        raise ValueError("Could not locate rental expense sentence in scenario text")
    numbers_part = m.group(1)
    # Find all matches of "$ value million in year"
    entry_pattern = re.compile(r"\$\s*([0-9,.]+)\s*million\s*in\s*(\d{4})", re.IGNORECASE)
    expenses = {}
    for num, year in entry_pattern.findall(numbers_part):
        value = float(num.replace(',', ''))
        expenses[int(year)] = value
    return expenses


def main():
    parser = argparse.ArgumentParser(description="Compute rental expense ratio 2005 vs 2004")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario text (excerpt containing needed information)
    scenario_text = textwrap.dedent("""
        rental expense , net of sublease income , was $ 254 million in 2005 , $ 217 million in 2004 and $ 223 million in 2003 .
    """)

    expenses = extract_rental_expenses(scenario_text)
    try:
        ratio = expenses[2005] / expenses[2004]
    except KeyError as e:
        raise ValueError(f"Missing expense for year {e}")

    # Round to 2 decimal places as in expected answer (1.17)
    ratio_rounded = round(ratio + 1e-8, 2)  # small epsilon to avoid rounding issues

    with open(args.output, "w") as f:
        f.write(str(ratio_rounded))

if __name__ == "__main__":
    main()