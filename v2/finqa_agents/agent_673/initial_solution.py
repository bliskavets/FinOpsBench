import sys, re, json

def extract_numbers(text):
    """Extract the 2018 and 2017 numbers for the row that starts with
    'held for investment' from the markdown table embedded in the text."""
    # Regex that captures two numeric fields (can contain commas) after the row label
    pattern = re.compile(r"\|\s*held for investment\s*\|\s*\$?\s*([\d,]+)\s*\|\s*\$?\s*([\d,]+)\s*\|", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find 'held for investment' row in the provided text")

    # Remove any thousand separators and convert to int
    value_2018 = int(match.group(1).replace(",", ""))
    value_2017 = int(match.group(2).replace(",", ""))
    return value_2018, value_2017


def compute_growth_rate(current, previous):
    """Return growth rate as a string formatted with one decimal place and a percent sign."""
    growth_rate = (current - previous) / previous * 100.0
    # Round to one decimal place following typical financial rounding
    growth_rate_rounded = round(growth_rate, 1)
    # Format with percentage sign
    return f"{growth_rate_rounded}%"


def main():
    # The entire scenario text (truncated to what we actually need – the table row)
    scenario_text = """
|$ in millions|as of december 2018|as of december 2017|
|-|-|-|
|held for investment|$ 120997|$ 124504|
|held for sale|8602|9838|
|at fair value|7983|9404|
|total|$ 137582|$ 143746|
"""

    value_2018, value_2017 = extract_numbers(scenario_text)
    answer = compute_growth_rate(value_2018, value_2017)

    # Read command-line arguments
    output_path = None
    for i, arg in enumerate(sys.argv):
        if arg == "--output" and i + 1 < len(sys.argv):
            output_path = sys.argv[i + 1]
            break

    if output_path is None:
        print("Error: --output argument not provided", file=sys.stderr)
        sys.exit(1)

    # Write the answer to the designated file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
