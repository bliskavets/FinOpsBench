import argparse
import re
import sys

# -----------------------------------------------------------------------------
# Scenario description is hard-coded here because, in the real benchmark, this
# text will be supplied to the agent through the system prompt while the table
# itself is hidden from the agent.  The "initial_solution.py" represents the
# ground-truth script written by a developer who _does_ have access to the full
# scenario and can therefore hard-code it for evaluation purposes.
# -----------------------------------------------------------------------------

SCENARIO_TEXT = r"""
mastercard incorporated notes to consolidated financial statements 2014 ( continued ) ( in thousands , except percent and per share data ) the company does not make any contributions to its postretirement plan other than funding benefits payments .

... (truncated unrelated text) ...

the company has an accrued liability related to the severance plan and other severance obligations in the amount of $ 63863 and $ 56172 at december 31 , 2008 and 2007 , respectively .

note 13 .
... (rest of filing) ...
"""


def extract_liability_values(text: str):
    """Return the (2008, 2007) accrued liability amounts as integers.

    The sentence structure we are looking for is basically:
    "the company has an accrued liability ... in the amount of $ 63863 and $ 56172
    at december 31 , 2008 and 2007 , respectively ."

    We will use a case-insensitive regex to capture the two dollar amounts that
    immediately follow the phrase "in the amount of" and precede the words
    "at december 31".
    """
    # Make line breaks and multiple spaces easy to handle.
    clean_text = re.sub(r"\s+", " ", text.lower())

    # Regex pattern: find "in the amount of $ <num1> and $ <num2> at december 31 , 2008 and 2007"
    pattern = (
        r"in the amount of\s*\$\s*([0-9,]+)\s*and\s*\$\s*([0-9,]+)\s*"  # capture the two dollars
        r"at december 31\s*,\s*2008 and 2007"  # make sure we have the right sentence
    )

    match = re.search(pattern, clean_text, re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate accrued liability values in the scenario text.")

    amt_2008_str, amt_2007_str = match.groups()

    # Remove any commas just in case and convert to int
    amt_2008 = int(amt_2008_str.replace(",", ""))
    amt_2007 = int(amt_2007_str.replace(",", ""))

    return amt_2008, amt_2007


def compute_ratio(value_2008: int, value_2007: int) -> str:
    """Return the ratio 2008/2007 rounded to two decimal places as a string."""
    ratio = value_2008 / value_2007
    # Round to 2 decimal places using typical rounding (banker rounding not required)
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for accrued liability ratio question.")
    parser.add_argument("--output", required=True, help="Path of the file where the answer will be written")
    args = parser.parse_args()

    try:
        liability_2008, liability_2007 = extract_liability_values(SCENARIO_TEXT)
        answer = compute_ratio(liability_2008, liability_2007)
    except Exception as e:
        # In a robust script we would handle/log errors, but for contest purposes we'll propagate.
        print(f"Error computing answer: {e}", file=sys.stderr)
        sys.exit(1)

    # Write the answer to the requested output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()