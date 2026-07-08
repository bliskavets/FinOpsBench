import argparse
from pathlib import Path

# Import tool abstractions created in tools.py
from tools import (
    get_remarketing_amount,
    compute_absolute_difference,
)


# -----------------------------------------------------------------------------
# correct_plan.py (non-augmented version)
# -----------------------------------------------------------------------------
# This script demonstrates the *reference* chain-of-thought an agent should be
# able to discover by combining the available tools.  It is deliberately
# limited to using only those helpers – no direct SQL or hidden constants.
# -----------------------------------------------------------------------------

def solve() -> str:
    """Return the answer to the question as a *string*.

    Question (for reference):
        What was the change in billions in remarketing programs between
        December 31, 2013 and December 31, 2012?
    """

    # Step 1 ─ Retrieve the amount (in billions) for each year via the tool.
    amount_2013 = get_remarketing_amount(2013)
    amount_2012 = get_remarketing_amount(2012)

    # Step 2 ─ Compute the absolute change using the provided arithmetic helper.
    delta = compute_absolute_difference(amount_2013, amount_2012)

    # Step 3 ─ Format the answer exactly as required ("0.9", not "0.90").
    answer: str
    if float(delta).is_integer():
        # Represent whole-number differences without a decimal point.
        answer = str(int(delta))
    else:
        # Trim insignificant trailing zeros (e.g., 0.90 ➜ 0.9).
        answer = ("%f" % delta).rstrip("0").rstrip(".")

    return answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the correct answer using tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    result = solve()
    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()
