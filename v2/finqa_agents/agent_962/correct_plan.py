import argparse

from tools import get_proceeds_new_securitizations

"""
correct_plan.py

Implements the reference (ground-truth) plan for computing the answer to the
question:
    "What was the change in billions of proceeds from new securitizations from
     2007 to 2008?"

The plan relies exclusively on the public tool layer defined in tools.py: we
fetch the 2008 and 2007 proceeds separately and calculate the arithmetic
difference (2008 minus 2007).  The resulting figure is written to the file
supplied via the --output CLI argument.
"""


def compute_change_2008_vs_2007() -> float:
    """Fetch numbers through tools and return the change (2008 − 2007)."""
    proceeds_2008 = get_proceeds_new_securitizations(2008)
    proceeds_2007 = get_proceeds_new_securitizations(2007)

    if proceeds_2008 is None or proceeds_2007 is None:
        raise ValueError("Required data missing in database; cannot compute answer.")

    change = proceeds_2008 - proceeds_2007
    # One-decimal precision matches the formatting of the scenario.
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    change = compute_change_2008_vs_2007()

    # Represent as tidy string (e.g. "-9.3").  Avoid trailing ".0" when not needed.
    answer_str = (
        str(int(change)) if change == int(change) else str(change)
    )

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
