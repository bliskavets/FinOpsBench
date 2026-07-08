import argparse
import json

# Step 1: Represent the table that is embedded in the scenario description.
# The table has the following structure (values in millions):
#   Year | weighted average shares outstanding for basic net EPS | effect of dilutive stock options and other equity awards | weighted average shares outstanding for diluted net EPS
#   2007 | 235.5 | 2.0 | 237.5
#   2006 | 243.0 | 2.4 | 245.4
#   2005 | 247.1 | 2.7 | 249.8
# We only need the diluted values for 2005 and 2006 to answer the question.

table = {
    2007: {
        "basic": 235.5,
        "dilutive_effect": 2.0,
        "diluted": 237.5,
    },
    2006: {
        "basic": 243.0,
        "dilutive_effect": 2.4,
        "diluted": 245.4,
    },
    2005: {
        "basic": 247.1,
        "dilutive_effect": 2.7,
        "diluted": 249.8,
    },
}

def compute_change(start_year: int, end_year: int) -> float:
    """Return the change in weighted average diluted shares from end_year to start_year.

    A negative value means a decrease from start_year to end_year.
    """
    start_value = table[start_year]["diluted"]
    end_value = table[end_year]["diluted"]
    change = end_value - start_value
    # Round to one decimal to match the way the answer is usually presented
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute change in weighted average diluted shares between two years.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # According to the question we need the change between 2005 and 2006
    change = compute_change(2005, 2006)

    # The expected answer format is a string representing the number (with sign)
    answer = str(change)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()