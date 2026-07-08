import argparse
import re

# Scenario description string (excerpt relevant to the task)
SCENARIO_TEXT = (
    "As of September 27 , 2008 and September 29 , 2007 , $ 11.3 billion and $ 6.5 billion , respectively , "
    "of the company 2019s cash , cash equivalents , and short- term investments were held by foreign subsidiaries."
)

def extract_increase(text: str) -> float:
    """Extract the two dollar amounts (in billions) for the two dates and return their difference."""
    # Regex that captures: date1, date2, amount1, amount2
    pattern = re.compile(
        r"As of\s+([A-Za-z]+\s+\d{1,2}\s*,\s*\d{4})\s+and\s+([A-Za-z]+\s+\d{1,2}\s*,\s*\d{4})\s*,\s*\$\s*([0-9]+\.[0-9]+)\s*billion\s+and\s+\$\s*([0-9]+\.[0-9]+)\s*billion",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the required numbers in the scenario text.")

    amount1 = float(match.group(3))  # 2008 amount in billions
    amount2 = float(match.group(4))  # 2007 amount in billions

    return round(amount1 - amount2, 1)  # keep one decimal place as in the answer


def main():
    parser = argparse.ArgumentParser(description="Compute increase in foreign subsidiaries cash holdings.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    increase = extract_increase(SCENARIO_TEXT)

    # Write the answer (as a string) to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()