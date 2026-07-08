import argparse
import re

def extract_unrealized_losses_sum(text: str) -> int:
    """Extract the two dollar amounts from the table and return their sum as int."""
    # Regular expression to capture numbers that appear right after a dollar sign
    pattern = re.compile(r"\$\s*([0-9,]+)")
    amounts = [int(num.replace(",", "")) for num in pattern.findall(text)]
    if len(amounts) < 2:
        raise ValueError("Could not find two dollar amounts in the provided text.")
    # According to the table, the first two dollar amounts correspond to 2009 and 2008 balances.
    return amounts[0] + amounts[1]


def main():
    parser = argparse.ArgumentParser(description="Compute total balance in accumulated other comprehensive loss for two years.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # Scenario text with embedded table (only the relevant fragment is needed for parsing)
    scenario_text = """
    the table below represents unrealized losses related to derivative amounts included in 201caccumulated other comprehensive loss 201d for the years ended december 31 , ( in thousands ) : balance in accumulated other comprehensive loss .
    ----
    Table:

    |contract type|balance in accumulated other comprehensive loss 2009|balance in accumulated other comprehensive loss 2008|
    |-|-|-|
    |interest rate swaps|$ 13053|$ 18874|
    ----
    """

    total = extract_unrealized_losses_sum(scenario_text)

    # Write the answer as a string
    with open(args.output, "w") as f:
        f.write(str(total))

if __name__ == "__main__":
    main()