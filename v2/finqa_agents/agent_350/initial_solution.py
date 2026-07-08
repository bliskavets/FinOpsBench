import argparse
import re
import sys


def extract_numbers(text):
    """Extract numeric values for fair value (millions) and the percentage from the table."""
    # Find the first occurrence of "$ <number>" – this corresponds to the 2008 fair value of net assets in foreign currencies
    fair_val_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", text)
    if not fair_val_match:
        raise ValueError("Could not find fair value of net assets in foreign currencies for 2008.")
    fair_value = float(fair_val_match.group(1))

    # Find the first percentage value (e.g., "7.8%") – this is the 2008 percentage of total net assets
    perc_match = re.search(r"([0-9]+(?:\.[0-9]+)?)%", text)
    if not perc_match:
        raise ValueError("Could not find percentage of fair value of total net assets for 2008.")
    percentage = float(perc_match.group(1))

    return fair_value, percentage


def compute_total_net_assets(fair_value_millions: float, percentage: float) -> float:
    """Compute total net assets given fair value in millions and its percentage share."""
    return fair_value_millions / (percentage / 100.0)


def main():
    parser = argparse.ArgumentParser(description="Compute total net assets for 2008 and write result to --output file")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Scenario description with table (excerpt needed for extraction)
    scenario_with_table = """
    |( in millions of u.s . dollars )|2008|2007|
    |-|-|-|
    |fair value of net assets denominated in foreign currencies|$ 1127|$ 1651|
    |percentage of fair value of total net assets|7.8% ( 7.8 % )|9.9% ( 9.9 % )|
    |pre-tax impact on equity of hypothetical 10 percent strengthening of the u.s . dollar|$ 84|$ 150|
    """

    fair_value, percentage = extract_numbers(scenario_with_table)
    total_assets = compute_total_net_assets(fair_value, percentage)

    # The correct answer is required with one decimal place as per the reference answer
    answer_str = f"{total_assets:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()