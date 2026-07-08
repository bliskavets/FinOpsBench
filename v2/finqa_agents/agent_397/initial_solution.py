import argparse, re, json, sys, os, textwrap

def extract_operating_profits(text: str):
    """Extracts the operating profit numbers for 2008-2010 from the provided scenario text.
    Returns a dict mapping year->value(int)."""
    # A very small and robust regex that looks for a line that begins with "operating profit" then captures three numbers
    # e.g. |operating profit|1502|1577|1433|
    pattern = re.compile(r"operating profit\|([^|]+)\|([^|]+)\|([^|]+)\|")
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find operating profit row in the text")

    # clean values (remove $ , spaces)
    values = []
    for group in match.groups():
        clean = group.replace("$", "").replace(",", "").strip()
        # Sometimes the value may include annotations like %( ) etc. Keep only digits and minus sign
        num_match = re.search(r"-?\d+", clean)
        if not num_match:
            raise ValueError(f"Could not parse numeric value from '{group}'")
        values.append(int(num_match.group()))

    # According to the provided table ordering is 2010, 2009, 2008 left to right
    return {2010: values[0], 2009: values[1], 2008: values[2]}


def compute_average(values_dict, years):
    total = sum(values_dict[y] for y in years)
    return round(total / len(years))  # rounding to nearest integer as in sample answer


SCENARIO_TEXT = textwrap.dedent("""
| ( in millions )|2010|2009|2008|
|-|-|-|-|
|net sales|$ 13235|$ 12201|$ 11473|
|operating profit|1502|1577|1433|
|operating margin|11.3% ( 11.3 % )|12.9% ( 12.9 % )|12.5% ( 12.5 % )|
|backlog at year-end|27500|26700|27200|
""")


def main():
    parser = argparse.ArgumentParser(description="Compute average operating profit for Aeronautics 2008-2010 and write answer.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer string will be written")
    args = parser.parse_args()

    profits = extract_operating_profits(SCENARIO_TEXT)
    average_profit = compute_average(profits, [2008, 2009, 2010])

    # The expected output is just the number as string
    answer = str(average_profit)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()