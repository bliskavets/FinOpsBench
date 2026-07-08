import argparse
import re
import sys

# ---------------------------------------------------------------------------
# Initial solution for computing the answer to the question:
# "what portion of the ipo net proceeds was used for redemptions of class b
#  and class c ( series i ) common stock on march 2008?"
# ---------------------------------------------------------------------------
# The solution below relies only on the scenario description & table text that
# were provided in the prompt.  It parses the numeric values from the table
# and carries out the required arithmetic (redemption / net IPO proceeds).
# ---------------------------------------------------------------------------

table_text = """
|( in billions )|
|-|-|
|net ipo proceeds|$ 19.1|
|march 2008 redemptions of class b and class c ( series i ) common stock|-13.4 ( 13.4 )|
|funding of escrow account|-3.0 ( 3.0 )|
|balance at september 30 2008|2.7|
|october 2008 redemptions of class c ( series ii ) and class c ( series iii ) common stock|-2.7 ( 2.7 )|
|balance of proceeds following october redemptions|$ 2014|
"""


def extract_first_number(text: str) -> float:
    """Helper: return the first numeric value (int or float) occurring in *text*.
    The number can optionally be prefixed with a sign and/or a $."""
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", text)
    if not match:
        raise ValueError(f"No number found in line: {text}")
    return float(match.group(0))


def parse_table(table: str):
    """Parse the relevant rows we care about (net IPO proceeds and March 2008
    redemption) and return them as floats."""
    net_ipo = None
    redemption = None
    for line in table.splitlines():
        lower = line.lower()
        # detect net IPO proceeds
        if 'net ipo proceeds' in lower:
            net_ipo = extract_first_number(line)
        # detect march 2008 redemption line for class b & c (series i)
        if 'march 2008 redemptions' in lower and 'series i' in lower:
            # The line contains two numbers: a negative figure and the absolute
            # value in parentheses.  We want the *magnitude* of the redemption.
            # We'll capture all numeric occurrences and pick the maximum.
            nums = [float(n) for n in re.findall(r"[-+]?[0-9]*\.?[0-9]+", line)]
            if nums:
                redemption = max(nums)  # grab the positive magnitude
    if net_ipo is None or redemption is None:
        raise RuntimeError("Failed to locate required values in the table text.")
    return net_ipo, redemption


def compute_percentage(net_ipo: float, redemption: float) -> float:
    """Compute redemption / net_ipo as a percentage rounded to one decimal."""
    portion = redemption / net_ipo * 100
    return round(portion, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    net_ipo, redemption = parse_table(table_text)
    percentage = compute_percentage(net_ipo, redemption)

    answer = f"{percentage}%"  # format with percentage sign

    # Write the answer
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()