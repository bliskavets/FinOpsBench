import argparse
import re

# -----------------------------------------------------------------------------
# Initial solution file.
# This script is **only** responsible for reproducing the correct answer to the
# provided question using *hard-coded* scenario description and table. The goal
# here is to demonstrate the reasoning path – not to cheat by printing the
# solution directly.
# -----------------------------------------------------------------------------

SCENARIO_TABLE = """
|option expiration date|2009|
|-|-|
|option contract volumes ( barrels per day ) :||
|put options purchased|20000|
|call options sold|15000|
|average exercise price ( dollars per barrel ) :||
|put options|$ 50.50|
|call options|$ 90.50|
"""

QUESTION = (
    "was the average exercise price ( dollars per barrel ) of put options "
    "expiring in 2009 greater than that of call options?"
)


def extract_price(row_name: str, table: str) -> float:
    """Extract the price from a markdown table row.

    The row is expected to look like:
        |<row_name>|$ <number>|
    For example:
        |put options|$ 50.50|
    """
    # Build a regex that matches a table row beginning with '|' <row_name> '|'
    # and captures a number that can contain a decimal part.
    pattern = rf"\|\s*{re.escape(row_name)}\s*\|\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*\|"
    match = re.search(pattern, table, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find price for row '{row_name}' in the table.")
    return float(match.group(1))


def answer_question() -> str:
    """Answer the financial question based on the extracted prices."""
    put_price = extract_price("put options", SCENARIO_TABLE)
    call_price = extract_price("call options", SCENARIO_TABLE)

    # Compare prices according to the question
    return "yes" if put_price > call_price else "no"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for the synthetic environment question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    result = answer_question().strip()

    # Write the answer to the requested file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
