import argparse
import re

# Scenario description provided (excluding the table – we only need the narrative text)
SCENARIO = (
    "entergy louisiana , llc and subsidiaries management 2019s financial discussion and analysis plan to spin off the utility 2019s transmission business see the 201cplan to spin off the utility 2019s transmission business 201d section of entergy corporation and subsidiaries management 2019s financial discussion and analysis for a discussion of this matter , including the planned retirement of debt and preferred securities .\n"
    "results of operations net income 2011 compared to 2010 net income increased $ 242.5 million primarily due to a settlement with the irs related to the mark-to-market income tax treatment of power purchase contracts , which resulted in a $ 422 million income tax benefit .\n"
    "the net income effect was partially offset by a $ 199 million regulatory charge , which reduced net revenue , because a portion of the benefit will be shared with customers .\n"
    "see note 3 to the financial statements for additional discussion of the settlement and benefit sharing .\n"
    "2010 compared to 2009 net income decreased slightly by $ 1.4 million primarily due to higher other operation and maintenance expenses , a higher effective income tax rate , and higher interest expense , almost entirely offset by higher net revenue .\n"
)


def extract_number(pattern: str, text: str) -> float:
    """Return the first number (as float) that matches the given regex pattern in the text."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in the scenario text.")
    return float(match.group(1))


def compute_ratio() -> float:
    """Extract the required figures from the scenario and return the rounded ratio."""
    # Net income increase figure (e.g. "$ 242.5 million")
    inc_pattern = r"increased\s*\$\s*([0-9]+\.?[0-9]*)\s*million"
    increase_amount = extract_number(inc_pattern, SCENARIO)

    # Income-tax benefit figure (e.g. "$ 422 million income tax benefit")
    benefit_pattern = r"\$\s*([0-9]+\.?[0-9]*)\s*million\s*income tax benefit"
    benefit_amount = extract_number(benefit_pattern, SCENARIO)

    ratio = benefit_amount / increase_amount
    # Round to two decimals as presented in the answer
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    ratio = compute_ratio()

    # Write as string (e.g. "1.74")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
