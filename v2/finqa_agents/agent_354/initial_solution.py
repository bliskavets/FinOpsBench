import argparse
import re
import statistics


def extract_contributions(text: str):
    """Extract the three yearly 401k contribution figures for 2002, 2001 and 2000
    from the disclosure text and return them as integers in the order
    [2002, 2001, 2000]."""
    # Look for the sentence that starts with our key phrase
    key_phrase = "company contributed approximately"
    idx = text.lower().find(key_phrase)
    if idx == -1:
        raise ValueError("Unable to locate contribution sentence in the text.")

    # Extract a reasonable slice (the sentence) to apply regex on
    slice_text = text[idx: idx + 200]  # 200 chars should be enough to capture numbers

    # Regex for three monetary amounts possibly containing commas
    pattern = re.compile(r"\$\s*([\d,]+)\s*,?\s*\$?\s*([\d,]+)\s*and\s*\$?\s*([\d,]+)")
    match = pattern.search(slice_text)
    if not match:
        raise ValueError("Failed to extract dollar amounts from contribution sentence.")

    amounts = [int(num.replace(',', '')) for num in match.groups()]
    return amounts  # [2002, 2001, 2000]


def compute_average(amounts):
    return statistics.mean(amounts)


def main():
    parser = argparse.ArgumentParser(description="Compute average company 401k match 2000-2002")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Scenario disclosure text (excerpt). In a real setting this would come from a file or API.
    scenario_text = (
        "american tower corporation ... the company contributed approximately $ 979000 , "
        "$ 1540000 and $ 1593000 to the plan for the years ended december 31 , 2002 , 2001 and 2000 , respectively ."
    )

    contributions = extract_contributions(scenario_text)
    average_contribution = compute_average(contributions)

    # Write answer as a float with 5 decimal precision similar to provided correct answer
    with open(args.output, 'w') as f:
        f.write(f"{average_contribution:.5f}")


if __name__ == "__main__":
    main()
