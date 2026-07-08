import argparse
import re
import textwrap

# Scenario description embedded as a raw multiline string. In later stages this would be supplied
# externally, but for the purpose of the initial solution we hard-code the portion that contains
# the information we need so that we can demonstrate the logic that extracts the answer rather
# than hard-coding the result.
SCENARIO_DESCRIPTION = textwrap.dedent("""
The total fair value of restricted stock and performance awards vested was $ 33.7 million for the year ended
December 31 , 2017 , $ 20.0 million for the 2016 fiscal transition period and $ 17.4 million and $ 15.0 million ,
respectively , for the years ended May 31 , 2016 and 2015 .
""")

def extract_vested_values(description: str):
    """Return a list of the dollar amounts (float) that appear in the sentence describing
    the total fair value of restricted stock and performance awards vested.

    The sentence pattern is:
        ... was $ XX.X million for ... , $ YY.Y million for ... and $ ZZ.Z million and $ AA.A million ...
    which yields four dollar figures. We only need the first two (2017 and 2016 fiscal transition).
    """
    # Regex: dollar sign, optional spaces, number (with decimal), spaces, 'million'
    pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", re.IGNORECASE)
    matches = pattern.findall(description)
    return [float(m) for m in matches]

def compute_percentage_change(new_value: float, old_value: float):
    """Compute percentage change from old_value to new_value and round to nearest whole number."""
    change = (new_value - old_value) / old_value * 100.0
    # Round to nearest whole number (0.5 and above rounds up as in financial reporting)
    rounded = int(round(change))
    return f"{rounded}%"

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in vested fair value from 2016 to 2017")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    values = extract_vested_values(SCENARIO_DESCRIPTION)
    if len(values) < 2:
        raise ValueError("Could not extract the necessary values from the scenario description.")

    value_2017, value_2016_transition = values[0], values[1]
    answer = compute_percentage_change(value_2017, value_2016_transition)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
