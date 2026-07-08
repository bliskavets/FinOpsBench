import argparse
import re

SCENARIO = """
2015 and 2014 was $ 1.5 billion and $ 1.3 billion .
... (scenario truncated for brevity in this comment) ...
|weighted average common shares outstanding for diluted computations|314.7|322.4|326.5|
----
"""


def extract_diluted_row(scenario: str):
    """Extract the numeric values for the diluted computations row.

    Returns tuple (value_2015, value_2014, value_2013) as floats.
    """
    # Regex pattern to match the table row for diluted computations.
    pattern = re.compile(
        r"\|\s*weighted average common shares outstanding for diluted computations\s*\|"  # row header
        r"\s*([0-9]+(?:\.[0-9]+)?)\s*\|"  # 2015 number
        r"\s*([0-9]+(?:\.[0-9]+)?)\s*\|"  # 2014 number
        r"\s*([0-9]+(?:\.[0-9]+)?)\s*\|",  # 2013 number
        re.IGNORECASE,
    )

    match = pattern.search(scenario)
    if not match:
        raise ValueError("Could not find the diluted computations row in the scenario description.")

    # Extract the three captured numeric strings and convert them to float
    value_2015, value_2014, value_2013 = map(float, match.groups())
    return value_2015, value_2014, value_2013


def compute_change_2013_to_2014(value_2014: float, value_2013: float) -> str:
    """Compute change from 2013 to 2014 rounded to one decimal and return as string with sign."""
    change = value_2014 - value_2013
    # format with one decimal; `+` sign is not necessary; keep negative sign if any
    formatted = f"{change:.1f}"
    return formatted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Extract numbers from scenario
    _, value_2014, value_2013 = extract_diluted_row(SCENARIO)

    # Compute change
    answer = compute_change_2013_to_2014(value_2014, value_2013)

    # Write answer to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
