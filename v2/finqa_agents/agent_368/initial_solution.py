import argparse
import re

SCENARIO_TEXT = """
35% ( 35 % ) due primarily to certain undistributed foreign earnings for which no u.s .
...
(as provided in the prompt)
"""  # Truncated for brevity - in real environment you would keep the full text.

# For the purpose of the initial solution we include only the sentences that matter
SCENARIO_TEXT = (
    "as of september 29 , 2012 and september 24 , 2011 , $ 82.6 billion and $ 54.3 billion , respectively , "
    "of the company's cash , cash equivalents and marketable securities were held by foreign subsidiaries and "
    "are generally based in u.s ."
)


def extract_increase(text: str) -> float:
    """Extract the two dollar values mentioned for 2012 and 2011 foreign held cash and return the difference."""
    # We look for a pattern that captures two monetary values expressed in billions.
    pattern = re.compile(
        r"as of september 29 , 2012 and september 24 , 2011 , \$\s*([0-9]+(?:\.[0-9]+)?)\s*billion and \$\s*([0-9]+(?:\.[0-9]+)?)\s*billion",
        flags=re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the foreign subsidiaries cash sentence in the scenario text.")

    value_2012 = float(match.group(1))
    value_2011 = float(match.group(2))
    return round(value_2012 - value_2011, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute increase in foreign-held cash between 2011 and 2012.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    increase = extract_increase(SCENARIO_TEXT)

    # Write the answer as string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()
