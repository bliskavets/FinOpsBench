import argparse
import re
import textwrap

# Full scenario description (trimmed to relevant sentence to keep code readable)
SCENARIO = textwrap.dedent("""
property , plant and equipment depreciation expense amounted to $ 405 , $ 392 , and $ 374 for the years ended december 31 , 2015 , 2014 and 2013 , respectively and was included in depreciation and amortization expense in the accompanying consolidated statements of operations .
""")


def extract_depreciation_expenses(text: str):
    """Parse the scenario description and return the three yearly depreciation expenses.

    We look for the sentence that contains the phrase
    "depreciation expense amounted to" and then capture the first three dollar
    amounts that appear after that phrase. The problem statement guarantees
    that these are the expenses for 2015, 2014 and 2013 respectively.
    """
    # Locate the sentence of interest first to avoid picking up unrelated dollars
    pattern_sentence = re.compile(r"depreciation expense amounted to[^.]*\.", re.IGNORECASE)
    match = pattern_sentence.search(text)
    if not match:
        raise ValueError("Could not locate the depreciation expense sentence in the scenario description.")

    sentence = match.group(0)

    # Extract the dollar amounts that follow the "$" symbol
    amounts = re.findall(r"\$\s*([0-9]+)", sentence)
    if len(amounts) < 3:
        raise ValueError("Expected at least three depreciation expense figures but found fewer.")

    # Convert to integers and take the first three (2015, 2014, 2013)
    expenses = list(map(int, amounts[:3]))
    return expenses  # returns [405, 392, 374]


def compute_change_in_accumulated_depreciation(expenses):
    """Change in accumulated depreciation equals the sum of the three yearly expenses."""
    return sum(expenses)


def main():
    parser = argparse.ArgumentParser(description="Solve the accumulated depreciation change question.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    expenses = extract_depreciation_expenses(SCENARIO)
    accumulated_change = compute_change_in_accumulated_depreciation(expenses)

    # Write the answer as plain text
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(accumulated_change))


if __name__ == "__main__":
    main()