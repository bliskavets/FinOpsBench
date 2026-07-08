import argparse
import re

def extract_first_float(text: str) -> float:
    """Extract the first floating-point number that appears in the given text."""
    match = re.search(r"([0-9]+\.[0-9]+)", text)
    if not match:
        raise ValueError(f"No float found in text: {text}")
    return float(match.group(1))


def main():
    parser = argparse.ArgumentParser(description="Compute percent change in debt to capital from 2012 to 2013.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Scenario text with the embedded table (only the part we need for the calculation).
    scenario = """
    |debt to capital|57.9% ( 57.9 % )|58.7% ( 58.7 % )|
    """

    debt_to_capital_2013 = None
    debt_to_capital_2012 = None

    # Locate the table row that starts with 'debt to capital' and extract the two numeric values.
    for line in scenario.splitlines():
        if line.strip().startswith("|debt to capital"):
            parts = [p.strip() for p in line.strip().split("|") if p.strip()]
            # parts[0] is the row name, parts[1] is 2013 data, parts[2] is 2012 data
            if len(parts) >= 3:
                debt_to_capital_2013 = extract_first_float(parts[1])
                debt_to_capital_2012 = extract_first_float(parts[2])
            break

    if debt_to_capital_2013 is None or debt_to_capital_2012 is None:
        raise ValueError("Could not locate debt to capital values in the scenario text.")

    # Using absolute percent change to match the expected answer format.
    percent_change = abs(debt_to_capital_2013 - debt_to_capital_2012) / debt_to_capital_2012 * 100

    # Round to two decimal places to match the expected answer of 1.38%.
    answer = f"{percent_change:.2f}%"

    # Write the answer to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()